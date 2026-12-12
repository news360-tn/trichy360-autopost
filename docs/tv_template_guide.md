# TV reel templates (reel/tv360.py)

A template is ONE PNG, 1080x1920, saved as `reel/assets/tv/<name>.png`, plus one entry in `TEMPLATES` (reel/tv360.py) that says where the
news picture window is and where the text goes (CSS). The picture sits ABOVE the template inside the window; text sits above both.

Layout of `template_red` (1080x1920 px), keep these zones in a new template or tell the developer the new numbers:

| Zone | y range | What goes there |
|---|---|---|
| top decoration | 0 - 190 | page badge "திருச்சி 360 செய்திகள்" (x 44-630) and round logo (x 930-1042) are drawn by code on top - keep it calm |
| picture window | x 29-1050, y 255-920 (cut to transparent in the PNG) | the news picture; date chip, place tag, "AI Illustration" label sit on it |
| headline shape | y 814 - 1107 (white, slanted) | headline text in black, x 132-952 |
| body | y 1140 - 1560 | yellow fact bar (y 1160) + white subtitles (y 1310) + source line (y 1500): plain, dark, low detail |
| bottom | y 1600 - 1920 | decoration + handle bar |
