import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "node:path";

export default defineConfig({
  plugins: [react()],
  build: {
    chunkSizeWarningLimit: 1500,
    rollupOptions: {
      input: { main: resolve(__dirname, "index.html"), phone: resolve(__dirname, "phone.html"), impact: resolve(__dirname, "impact.html"), listen: resolve(__dirname, "listen.html"), listenResults: resolve(__dirname, "listen-results.html"), pilot: resolve(__dirname, "pilot.html") },
      output: {
        // vendor split: the 3D libraries only load with the lazy 3D stage
        manualChunks(id) {
          if (id.includes("preload-helper") || id.includes("commonjsHelpers")) return "react"; // keep tiny helpers out of the 3D chunks
          if (!id.includes("node_modules")) return undefined;
          if (/[\\/]node_modules[\\/]three[\\/]/.test(id)) return "three";
          if (/@react-three|three-stdlib|troika|camera-controls|maath|meshline|zustand|suspend-react|its-fine/.test(id)) return "r3f";
          if (/[\\/]node_modules[\\/](react|react-dom|scheduler)[\\/]/.test(id)) return "react";
          return undefined;
        },
      },
    },
  },
  server: { port: 5173 },
});
