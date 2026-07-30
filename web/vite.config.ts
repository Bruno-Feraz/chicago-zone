import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Su GitHub Pages: https://bruno-feraz.github.io/chicago-zone/
export default defineConfig({
  plugins: [react()],
  base: "/chicago-zone/",
});
