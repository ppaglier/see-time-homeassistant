# Brand sources

The SVG files here are the sources of the PNG images in
`custom_components/see_time_light_plug/brand/`. Home Assistant only reads PNG files there, so the SVG
sources live outside that folder.

`icon.svg` is a vector version of the official **Seetime Smart** app icon (Ogemray, the maker of the plug),
with transparent corners (no white border). `logo.svg` reuses that exact icon next to the *See-Time* wordmark.

| Image | Size |
|---|---|
| `icon.png` | 256 × 256 |
| `icon@2x.png` | 512 × 512 |
| `logo.png` | shortest side between 128 and 256 |
| `logo@2x.png` | shortest side between 256 and 512 |

## Regenerate the PNGs

Rendered with [librsvg](https://gitlab.gnome.org/GNOME/librsvg) (`brew install librsvg`), which handles the
gradients and clip paths that ImageMagick's built-in SVG renderer does not:

```bash
B=custom_components/see_time_light_plug/brand
rsvg-convert -w 256 -h 256 docs/brand/icon.svg -o "$B/icon.png"
rsvg-convert -w 512 -h 512 docs/brand/icon.svg -o "$B/icon@2x.png"
rsvg-convert -h 160 docs/brand/logo.svg -o "$B/logo.png"
rsvg-convert -h 320 docs/brand/logo.svg -o "$B/logo@2x.png"
```

> For the icon to appear in the Home Assistant UI, these images must be submitted to the
> [home-assistant/brands](https://github.com/home-assistant/brands) repository, under the
> `see_time_light_plug` domain. This folder keeps the ready-to-submit set and its sources.
