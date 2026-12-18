import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The API is proxied so the browser talks to one origin and no CORS preflight sits on the streaming path.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": { target: "http://localhost:8000", changeOrigin: true } } },
});
