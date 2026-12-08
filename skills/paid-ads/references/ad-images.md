# Ad images when the agent cannot make images

Claude cannot generate images. So an image model makes only the **background plate**: a material, texture, still life or illustration with empty space where the text will go. Every word, the logo and the real product screenshot are set on top in code by `scripts/render_ads.py` (HTML and CSS rendered to PNG), so nothing is misspelled, invented or off-brand.

## Where the plate comes from

In order of preference:

1. **ChatGPT in the founder's browser,** if they are signed in: the agent pastes the prompt into a new chat, downloads the result, and never touches the account's settings or memory.
2. **The OpenAI image API** with the founder's key (in the environment, never typed by the agent). Models as listed in OpenAI's image generation guide on 2026-12-07: `gpt-image-2.6-sunburst` for detail and precise edits, `gpt-image-2.6-flare` for fast drafts (the 2.5 versions are also listed). Check the guide for current ids, sizes and prices before a run.
3. **Another image model:** Google's image models for photographic plates, FLUX for exact colour prompts, Recraft for vector illustration, Ideogram when a plate must contain letterforms (rarely: words go in code).
4. **No model at all:** a plate drawn in CSS (a colour, a gradient, a subtle noise texture), as in `templates/ads.json`. Often the best choice.

The founder may make the plates themselves; the agent then handles sizing and rendering.

## The prompt

Labelled blocks, the same order every time (`templates/image-prompt.md` has the structure and worked prompts):

```
PURPOSE: background plate for a <platform> ad, text will be set on top in code
CANVAS: <ratio>, <generation size>
LAYOUT: empty, calm space on the <left half / top third> for text; nothing within 6% of any edge
SUBJECT: <material, texture, still life or illustration>
MEDIUM: <photograph of a real material / flat illustration / paper cut>
PALETTE: <names and hex values from the brand>
LIGHTING: <soft daylight from the left, low contrast>
EXCLUDE: text, letters, numbers, logos, screens, user interfaces, charts, people, faces, hands
```

- A **style anchor** (the same lines for palette, medium and lighting) and one approved plate passed back as a style reference keep a set consistent.
- Iterate cheaply: four drafts at medium quality on the fast model, reject any with letterforms, faces, screens or clutter in the text area, fix with small edits, re-compose for the other ratios, then a final render.
- Log every prompt (`templates/prompt-log.csv`): file, model, prompt, date, kept or rejected. There is no seed to replay, so the log is how a plate is recreated.

## Looks to avoid

Anything generated with words, numbers, logos, product screens, dashboards or charts. Generated people, faces and hands. Glowing brains, robot hands, circuit boards, neon, holograms, purple-to-blue gradients, glass blobs, lens flare, stock-photo office staging. If it looks like generic AI art, it is rejected.

## Legibility

- Text at least about 40 pixels high on a 1080 pixel image; headlines 64 to 110 pixels; a proof element at least 36 pixels. A 1080 pixel ad shows at roughly 360 to 430 pixels on a phone.
- Contrast of at least 4.5 to 1 against the busiest part of the plate behind the text; the template's scrim (a gradient behind the text) handles this.
- Check every ad on the contact sheet (`scripts/contact_sheet.py`, about a quarter size), and show one to someone outside the project for three seconds: can they say what it is?

## Sizes and safe zones

The renderer's catalog (`render_ads.SIZES`): LinkedIn 1200x627, 1200x1200, 1080x1350; Meta 1080x1350, 1440x1440, 1080x1920; X 1200x1200, 1200x628; Reddit 1080x1350, 1080x1080, 1920x1080; Google 1200x628, 1200x1200, 960x1200. Safe zones: 6 percent on every side, and for 9:16 stories 14 percent at the top and 35 percent at the bottom. Generate plates a little larger than the biggest export at each ratio (for example 1088x1360 for 4:5, 1536x800 for 1.91:1, 1152x2048 for 9:16, with both sides multiples of 16).

## Names

`{date}_{platform}_{concept}-{angle}_{w}x{h}[_clean].png`, so every image ties to its test and its concept sheet line. Clean versions (no text or logo) are rendered for placements that require them.
