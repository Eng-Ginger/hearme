/* C codec test against protocol/test_vectors.json (via generated header).
 * Build: cc -std=c99 -Wall -Wextra -I.. test_packet.c -o test_packet */
#include <stdio.h>
#include "../hearme_packet.h"
#include "test_vectors_gen.h"

static int failures = 0;
#define CHECK(c, msg) do { if (!(c)) { printf("  FAIL %s: %s\n", v->name, msg); failures++; } } while (0)

int main(void) {
    int i;
    for (i = 0; i < HM_NVECS; i++) {
        const hm_vec_t *v = &HM_VECS[i];
        hm_packet_t p; int rc = hm_decode(v->payload, (size_t)v->len, &p);
        if (v->valid) {
            uint8_t out[40]; int n; size_t ml = 0; const uint8_t *md;
            CHECK(rc == HM_OK, "decode failed");
            if (rc != HM_OK) continue;
            CHECK(p.type == v->type, "type");
            CHECK(memcmp(p.rolling_id, v->rid, 4) == 0, "rolling id");
            CHECK(p.speed_raw == v->speed_raw && p.heading_raw == v->heading_raw, "speed/heading");
            CHECK(p.braking == v->braking && p.gps_valid == v->gps_valid && p.reversing == v->reversing, "flags");
            CHECK(p.has_position == v->has_pos, "has_position");
            if (v->has_pos) CHECK(p.lat_e7 == v->lat_e7 && p.lon_e7 == v->lon_e7, "position");
            if (p.type == HM_BUS) CHECK(strcmp(p.route, v->route) == 0 && p.door == v->door && p.ramp == v->ramp, "bus payload");
            if (hm_is_infra(p.type)) CHECK(p.short_code == v->short_code && strcmp(p.name, v->name_f) == 0, "infra payload");
            if (p.type == HM_PEDESTRIAN) CHECK(p.ped_flags == v->ped_flags, "pedestrian flags");
            CHECK(hm_verify(v->payload, (size_t)v->len, HM_TEST_FLEET_KEY, 32, v->epoch, 1), "mac verify");
            n = hm_encode(&p, HM_TEST_FLEET_KEY, 32, v->epoch, out, sizeof out);
            CHECK(n == v->len && memcmp(out, v->payload, (size_t)n) == 0, "re-encode bytes");
            n = hm_encode_adv(&p, HM_TEST_FLEET_KEY, 32, v->epoch, out, sizeof out);
            CHECK(n == v->adv_len && memcmp(out, v->adv, (size_t)n) == 0, "adv bytes");
            CHECK(n <= 31, "adv fits legacy 31 bytes");
            md = hm_parse_adv(v->adv, (size_t)v->adv_len, &ml);
            CHECK(md && ml == (size_t)v->len && memcmp(md, v->payload, ml) == 0, "parse_adv");
        } else if (strcmp(v->failure, "decode") == 0) {
            CHECK(rc != HM_OK, "expected decode error");
        } else {
            CHECK(rc == HM_OK, "decode should succeed");
            CHECK(!hm_verify(v->payload, (size_t)v->len, HM_TEST_FLEET_KEY, 32, v->epoch, 1), "expected mac failure");
        }
    }
    /* rolling id matches python reference for a known secret */
    {
        uint8_t id[4]; hm_rolling_id((const uint8_t *)"bike-001", 8, HM_VECS[0].epoch, id);
        if (memcmp(id, HM_VECS[0].rid, 4) != 0) { printf("  FAIL rolling_id derivation\n"); failures++; }
    }
    /* v1.1 scan response */
    {
        uint8_t sr[40]; size_t ml = 0; int n = hm_encode_scan_response(sr, sizeof sr);
        if (n != (int)sizeof HM_SR_EXPECTED || memcmp(sr, HM_SR_EXPECTED, sizeof HM_SR_EXPECTED) != 0) { printf("  FAIL scan response bytes\n"); failures++; }
        if (hm_encode_scan_response(sr, 17) != HM_ERR_BUF) { printf("  FAIL scan response buffer check\n"); failures++; }
        if (hm_parse_adv(HM_SR_EXPECTED, sizeof HM_SR_EXPECTED, &ml) != NULL) { printf("  FAIL scan response parsed as packet\n"); failures++; }
        for (i = 0; i < HM_SR_NCASES; i++) {
            const hm_sr_case_t *c = &HM_SR_CASES[i];
            if (hm_has_hearme_uuid(c->data, (size_t)c->len) != c->has_uuid) { printf("  FAIL scan response case %s\n", c->name); failures++; }
        }
        for (i = 0; i < HM_NVECS; i++)
            if (HM_VECS[i].valid && hm_has_hearme_uuid(HM_VECS[i].adv, (size_t)HM_VECS[i].adv_len)) { printf("  FAIL %s: v1 adv has uuid\n", HM_VECS[i].name); failures++; }
    }
    /* TX Power Level AD */
    {
        uint8_t sr[40]; int i, tx;
        if (hm_encode_scan_response_tx(sr, sizeof sr, HM_TX_DBM) != (int)sizeof HM_SR_TX_EXPECTED ||
            memcmp(sr, HM_SR_TX_EXPECTED, sizeof HM_SR_TX_EXPECTED) != 0) { printf("  FAIL tx scan response bytes\n"); failures++; }
        if (hm_encode_scan_response_tx(sr, 20, 0) != HM_ERR_BUF) { printf("  FAIL tx buffer check\n"); failures++; }
        for (i = 0; i < HM_TX_NCASES; i++) {
            const hm_tx_case_t *c = &HM_TX_CASES[i]; tx = 999;
            int got = hm_tx_power_from_ad(c->data, (size_t)c->len, &tx);
            if (got != c->has_tx || (got && tx != c->tx)) { printf("  FAIL tx case %s\n", c->name); failures++; }
        }
    }
    {   /* pedestrian beacon MAC with the public pedestrian key */
        hm_packet_t pp;
        if (hm_decode(HM_PED_PAYLOAD, sizeof HM_PED_PAYLOAD, &pp) != HM_OK || pp.type != HM_PEDESTRIAN ||
            !hm_verify(HM_PED_PAYLOAD, sizeof HM_PED_PAYLOAD, HM_PEDESTRIAN_KEY, 32, HM_PED_EPOCH, 1)) { printf("  FAIL pedestrian key payload\n"); failures++; }
    }
    {   /* adaptive advertising interval */
        int i;
        for (i = 0; i < HM_ADAPT_NCASES; i++)
            if (hm_adaptive_interval_ms((uint32_t)HM_ADAPT_CASES[i].nb) != HM_ADAPT_CASES[i].ms) { printf("  FAIL adaptive interval %lu\n", HM_ADAPT_CASES[i].nb); failures++; }
    }
    printf("C codec: %d vectors, %d scan-response cases, %d tx-power cases, %d adaptive-interval cases, %d failures\n", HM_NVECS, HM_SR_NCASES, HM_TX_NCASES, HM_ADAPT_NCASES, failures);
    return failures ? 1 : 0;
}
