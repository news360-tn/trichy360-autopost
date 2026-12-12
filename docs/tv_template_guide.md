# TV reel templates (reel/tv360.py)

A template is ONE PNG, 1080x1920, saved as `reel/assets/tv/<name>.png`, with the picture window cut to transparent, plus one line in
`TEMPLATES` (reel/tv360.py): `layout_css(window_top, window_bottom, white_shape_top, white_shape_bottom)` - all other positions follow.
The news picture sits BELOW the template (seen through the window); text sits above both.

Templates now: `template_news` (black, low red - the normal one), `template_breaking` (crime / accident), `template_power` (power cut),
`template_red`, and `template_end` (the closing card, no window). `template_for(topic)` picks one by news topic.

| template | window top | window bottom | white shape top | white shape bottom |
|---|---|---|---|---|
| template_news | 297 | 952 | 990 | 1202 |
| template_red / breaking / power | 255 | 920 | 959 | 1194 |

Layout of `template_red` (1080x1920 px), keep these zones in a new template or tell the developer the new numbers:

| Zone | y range | What goes there |
|---|---|---|
| top decoration | 0 - 190 | page badge "திருச்சி 360 செய்திகள்" (x 44-630) and round logo (x 930-1042) are drawn by code on top - keep it calm |
| picture window | x 29-1050, y 255-920 (cut to transparent in the PNG) | the news picture; date chip, place tag, "AI Illustration" label sit on it |
| headline shape | y 814 - 1107 (white, slanted) | headline text in black, x 132-952 |
| body | y 1140 - 1560 | yellow fact bar (y 1160) + white subtitles (y 1310) + source line (y 1500): plain, dark, low detail |
| bottom | y 1600 - 1920 | decoration + handle bar |
