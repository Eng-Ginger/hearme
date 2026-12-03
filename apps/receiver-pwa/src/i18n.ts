// Phone app languages: English, Arabic, Urdu, Hindi, French. Arabic and Urdu are right-to-left.
// English and Arabic alert texts come from receiver-core (text_en / text_ar, cross-language tested).
// Urdu, Hindi and French alert texts are built here from the event fields.
// DRAFT translations (Urdu, Hindi, French): to be checked by native speakers before any field use.
import type { AlertEvent } from "@hearme/receiver-core";
import type { VibPreset } from "@hearme/receiver-core";

export type Lang = "en" | "ar" | "ur" | "hi" | "fr";
export const LANGS: { id: Lang; name: string; speech: string; rtl: boolean }[] = [
  { id: "en", name: "English", speech: "en", rtl: false },
  { id: "ar", name: "العربية", speech: "ar", rtl: true },
  { id: "ur", name: "اردو", speech: "ur", rtl: true },
  { id: "hi", name: "हिन्दी", speech: "hi", rtl: false },
  { id: "fr", name: "Français", speech: "fr", rtl: false },
];
export const SPEECH_TAG: Record<Lang, string> = { en: "en-US", ar: "ar-SA", ur: "ur-PK", hi: "hi-IN", fr: "fr-FR" };

type Strings = {
  title: string; listening: string; paused: string; tapStart: string; tapStop: string; last: string; none: string;
  history: string; packets: string; source: string; noSource: string; speak: string; language: string;
  twoWay: string; crossing: string; twOff: string; twIdle: string; twSending: string;
  vibOnly: string; vibCustom: string; left: string; right: string; urgent: string; other: string; test: string;
  noVoice: string; presets: Record<VibPreset, string>;
};

export const T: Record<Lang, Strings> = {
  en: {
    title: "HearMe", listening: "Listening", paused: "Paused", tapStart: "Tap to start listening", tapStop: "Tap to pause",
    last: "Last alert", none: "No vehicles near you", history: "Recent", packets: "packets",
    source: "Receiving from the HearMe Lab simulated radio", noSource: "Waiting for the HearMe Lab radio…", speak: "Speak alerts", language: "Language",
    twoWay: "Let riders know I'm crossing", crossing: "I'm crossing", twOff: "Off. Nothing is sent.",
    twIdle: "On. Sends only at a crossing or after \"I'm crossing\".", twSending: "Sending an anonymous crossing signal",
    vibOnly: "Vibration only (no sound)", vibCustom: "Vibration patterns", left: "Left", right: "Right", urgent: "Urgent", other: "Other alert", test: "Test",
    noVoice: "No English voice on this device: text on screen only",
    presets: { two_short: "2 short", three_short: "3 short", one_long: "1 long", two_long: "2 long", short_long: "short + long" },
  },
  ar: {
    title: "اسمعني", listening: "يستمع", paused: "متوقف", tapStart: "اضغط لبدء الاستماع", tapStop: "اضغط للإيقاف",
    last: "آخر تنبيه", none: "لا توجد مركبات بالقرب منك", history: "الأحدث", packets: "حزمة",
    source: "يستقبل من الراديو المحاكى في مختبر اسمعني", noSource: "في انتظار راديو المختبر…", speak: "نطق التنبيهات", language: "اللغة",
    twoWay: "أخبر راكبي الدراجات أنني أعبر", crossing: "أنا أعبر", twOff: "متوقف. لا يُرسل شيء.",
    twIdle: "مفعّل. يُرسل فقط عند المعبر أو بعد \"أنا أعبر\".", twSending: "يُرسل إشارة عبور مجهولة الهوية",
    vibOnly: "اهتزاز فقط (بدون صوت)", vibCustom: "أنماط الاهتزاز", left: "يسار", right: "يمين", urgent: "عاجل", other: "تنبيه آخر", test: "تجربة",
    noVoice: "لا يوجد صوت عربي على هذا الجهاز: نص على الشاشة فقط",
    presets: { two_short: "قصيرتان", three_short: "3 قصيرة", one_long: "طويلة واحدة", two_long: "طويلتان", short_long: "قصيرة + طويلة" },
  },
  ur: {
    title: "HearMe", listening: "سن رہا ہے", paused: "رکا ہوا", tapStart: "سننا شروع کرنے کے لیے ٹیپ کریں", tapStop: "روکنے کے لیے ٹیپ کریں",
    last: "آخری انتباہ", none: "آپ کے قریب کوئی گاڑی نہیں", history: "حالیہ", packets: "پیکٹ",
    source: "HearMe Lab کے نقلی ریڈیو سے موصول ہو رہا ہے", noSource: "HearMe Lab ریڈیو کا انتظار…", speak: "انتباہ بول کر سنائیں", language: "زبان",
    twoWay: "سواروں کو بتائیں کہ میں سڑک پار کر رہا/رہی ہوں", crossing: "میں پار کر رہا/رہی ہوں", twOff: "بند۔ کچھ نہیں بھیجا جاتا۔",
    twIdle: "آن۔ صرف کراسنگ پر یا \"میں پار کر رہا/رہی ہوں\" کے بعد بھیجتا ہے۔", twSending: "گمنام کراسنگ سگنل بھیج رہا ہے",
    vibOnly: "صرف ارتعاش (آواز نہیں)", vibCustom: "ارتعاش کے انداز", left: "بائیں", right: "دائیں", urgent: "فوری", other: "دیگر انتباہ", test: "آزمائیں",
    noVoice: "اس آلے پر اردو آواز نہیں: صرف اسکرین پر متن",
    presets: { two_short: "2 مختصر", three_short: "3 مختصر", one_long: "1 لمبا", two_long: "2 لمبے", short_long: "مختصر + لمبا" },
  },
  hi: {
    title: "HearMe", listening: "सुन रहा है", paused: "रुका हुआ", tapStart: "सुनना शुरू करने के लिए टैप करें", tapStop: "रोकने के लिए टैप करें",
    last: "पिछली चेतावनी", none: "आपके पास कोई वाहन नहीं", history: "हाल की", packets: "पैकेट",
    source: "HearMe Lab के सिम्युलेटेड रेडियो से प्राप्त हो रहा है", noSource: "HearMe Lab रेडियो की प्रतीक्षा…", speak: "चेतावनी बोलकर सुनाएँ", language: "भाषा",
    twoWay: "राइडर्स को बताएँ कि मैं सड़क पार कर रहा/रही हूँ", crossing: "मैं पार कर रहा/रही हूँ", twOff: "बंद। कुछ नहीं भेजा जाता।",
    twIdle: "चालू। केवल क्रॉसिंग पर या \"मैं पार कर रहा/रही हूँ\" के बाद भेजता है।", twSending: "गुमनाम क्रॉसिंग संकेत भेज रहा है",
    vibOnly: "केवल कंपन (कोई आवाज़ नहीं)", vibCustom: "कंपन पैटर्न", left: "बायाँ", right: "दायाँ", urgent: "तत्काल", other: "अन्य चेतावनी", test: "जाँचें",
    noVoice: "इस डिवाइस पर हिंदी आवाज़ नहीं है: केवल स्क्रीन पर पाठ",
    presets: { two_short: "2 छोटे", three_short: "3 छोटे", one_long: "1 लंबा", two_long: "2 लंबे", short_long: "छोटा + लंबा" },
  },
  fr: {
    title: "HearMe", listening: "À l'écoute", paused: "En pause", tapStart: "Touchez pour écouter", tapStop: "Touchez pour mettre en pause",
    last: "Dernière alerte", none: "Aucun véhicule près de vous", history: "Récent", packets: "paquets",
    source: "Reçoit la radio simulée du HearMe Lab", noSource: "En attente de la radio du HearMe Lab…", speak: "Lire les alertes à voix haute", language: "Langue",
    twoWay: "Prévenir les cyclistes que je traverse", crossing: "Je traverse", twOff: "Désactivé. Rien n'est envoyé.",
    twIdle: "Activé. Envoi seulement à un passage piéton ou après « Je traverse ».", twSending: "Envoi d'un signal de traversée anonyme",
    vibOnly: "Vibrations seulement (sans son)", vibCustom: "Motifs de vibration", left: "Gauche", right: "Droite", urgent: "Urgent", other: "Autre alerte", test: "Tester",
    noVoice: "Pas de voix française sur cet appareil : texte à l'écran seulement",
    presets: { two_short: "2 courtes", three_short: "3 courtes", one_long: "1 longue", two_long: "2 longues", short_long: "courte + longue" },
  },
};

type Extra = "ur" | "hi" | "fr";
const VEH: Record<Extra, Record<string, string>> = {
  ur: { e_bike: "الیکٹرک سائیکل", e_scooter: "الیکٹرک اسکوٹر", tuk_tuk: "ٹک ٹک", car: "گاڑی", bus: "بس", motorcycle: "موٹر سائیکل" },
  hi: { e_bike: "इलेक्ट्रिक साइकिल", e_scooter: "इलेक्ट्रिक स्कूटर", tuk_tuk: "टुक-टुक", car: "कार", bus: "बस", motorcycle: "मोटरसाइकिल" },
  fr: { e_bike: "Vélo électrique", e_scooter: "Trottinette électrique", tuk_tuk: "Tuk-tuk", car: "Voiture", bus: "Bus", motorcycle: "Moto" },
};
const SIDE: Record<Extra, Record<string, string>> = {
  ur: { left: "آپ کے بائیں طرف سے", right: "آپ کے دائیں طرف سے", ahead: "آپ کے سامنے", behind: "آپ کے پیچھے سے", unknown: "" },
  hi: { left: "आपकी बाईं ओर से", right: "आपकी दाईं ओर से", ahead: "आपके सामने", behind: "आपके पीछे से", unknown: "" },
  fr: { left: "à votre gauche", right: "à votre droite", ahead: "devant vous", behind: "derrière vous", unknown: "" },
};
const PLACE: Record<Extra, Record<string, string>> = {
  ur: { bus_stop: "بس اسٹاپ", crossing: "زیبرا کراسنگ", school_zone: "اسکول زون" },
  hi: { bus_stop: "बस स्टॉप", crossing: "ज़ेब्रा क्रॉसिंग", school_zone: "स्कूल क्षेत्र" },
  fr: { bus_stop: "Arrêt de bus", crossing: "Passage piéton", school_zone: "Zone scolaire" },
};
const SEP: Record<Extra, string> = { ur: "، ", hi: ", ", fr: ", " };
const secs = (l: Extra, n: number) => (l === "fr" ? (n === 1 ? "1 seconde" : `${n} secondes`) : l === "hi" ? `${n} सेकंड` : `${n} سیکنڈ`);
const STOP: Record<Extra, string> = { ur: "رکیے! ", hi: "रुकिए! ", fr: "Stop ! " };
const NEAR: Record<Extra, (v: string) => string> = { ur: (v) => `${v} قریب ہے`, hi: (v) => `${v} पास में है`, fr: (v) => `${v} à proximité` };
const BUS: Record<Extra, (r: string) => string> = { ur: (r) => `بس ${r} آ رہی ہے`, hi: (r) => `बस ${r} आ रही है`, fr: (r) => `Le bus ${r} arrive` };

// rider app: "Pedestrian with low vision crossing ahead. Slow down and give way."
const PED: Record<Extra, string> = {
  ur: "کم بینائی والا شخص آگے سڑک پار کر رہا ہے۔ رفتار کم کریں اور راستہ دیں۔",
  hi: "आगे कम दृष्टि वाला व्यक्ति सड़क पार कर रहा है। धीमे चलें और रास्ता दें।",
  fr: "Piéton malvoyant qui traverse devant. Ralentissez et cédez le passage.",
};

/** Alert text in the chosen language. */
export function alertText(a: AlertEvent, lang: Lang): string {
  if (lang === "en") return a.text_en;
  if (lang === "ar") return a.text_ar;
  const l = lang;
  switch (a.kind) {
    case "vehicle_aware": return NEAR[l](VEH[l][a.type] ?? a.type);
    case "vehicle_warn": case "vehicle_urgent": {
      const parts = [VEH[l][a.type] ?? a.type, SIDE[l][a.side] ?? ""];
      if (a.seconds !== null) parts.push(secs(l, a.seconds));
      return (a.kind === "vehicle_urgent" ? STOP[l] : "") + parts.filter(Boolean).join(SEP[l]);
    }
    case "bus_arriving": return BUS[l](/Bus (\S+)/.exec(a.text_en)?.[1] ?? "");
    case "place": return `${PLACE[l][a.type] ?? a.type}: ${a.text_en.split(": ").slice(1).join(": ")}`;
    case "pedestrian_ahead": return PED[l];
    default: return a.text_en;
  }
}
