# TV reel look (reel/tv360.py)

**12 Dec night (owner: "the live design's text is good but it is not TV news"): `template="tvnews"` is the current choice.**
Full-screen picture (zoom + pan) with the live reels' text style (weight 900, white with a thick black outline), and a TV graphics
package at the bottom: red label tab (red "முக்கிய செய்தி" on serious news, black/yellow "மின்தடை" on power cuts), full-width white
headline strap with a light sweep, yellow key-point strap, black info bar (logo, page, date, place). Source chip top-left, logo bug and
"AI Illustration" top-right, district map with the town pin in the first scene. Scene 1: only the big outlined headline; the straps
fly in after it. Subtitles sit on the picture above the straps.


**12 Dec (owner): the default is now `template="pro"` - no template picture.** A fixed template shape did not suit headlines of different
lengths, so the pro look draws everything in code and sizes it from the measured text of each news:

- the picture fills the top of the screen (860-1060 px high: whatever the text block leaves), slow zoom + pan, fades into black;
  page badge, logo, date, "AI Illustration" and the place tag sit on it
- scene 1 (the first spoken sentence, 3-6.5 s): only the headline, very big (112 px down to 52, words pop in one by one) + its 2nd line in yellow
- scene 2 on: white headline box (red left bar, 2 lines down to 56 px), yellow key point bar (1-2 lines), subtitles 84 px with the spoken
  word in yellow and popping; stacked under the picture with even gaps, subtitles never move inside a reel
- all text weight 900; text kept in x 56-940 (Instagram's buttons on the right) and above y 1650 (caption)
- tags: red "முக்கிய செய்தி" on serious news, black/yellow "மின்தடை" on power-cut news
- end card drawn in code: black and yellow, logo, FOLLOW button, the closing words
- no moving time line, no fort / social bar at the bottom

The template system below is kept for reference.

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
