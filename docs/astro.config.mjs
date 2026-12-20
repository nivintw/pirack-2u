// SPDX-FileCopyrightText: © 2026 Tyler Nivin
// SPDX-License-Identifier: MIT

// @ts-check
import { defineConfig } from "astro/config";
import starlight from "@astrojs/starlight";

// https://astro.build/config
export default defineConfig({
  site: "https://nivintw.github.io",
  base: "/pirack-2u",
  integrations: [
    starlight({
      title: "Pi Rack 2U",
      description:
        "ESP32-S3-ETH ESPHome fan controller and thermal monitoring for a 2U Raspberry Pi rack",
      favicon: "/favicon.svg",
      logo: {
        src: "./src/assets/logo.svg",
        alt: "Pi Rack 2U",
      },
      social: [
        {
          icon: "github",
          label: "GitHub",
          href: "https://github.com/nivintw/pirack-2u",
        },
      ],
      editLink: {
        baseUrl: "https://github.com/nivintw/pirack-2u/edit/main/docs/",
      },
      lastUpdated: true,
      customCss: ["./src/styles/custom.css"],
      sidebar: [
        { label: "Overview", link: "/" },
        { label: "Hardware & Wiring", slug: "hardware" },
        { label: "Bring-Up & Home Assistant", slug: "bringup" },
      ],
    }),
  ],
});
