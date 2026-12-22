"""owner 14 Dec: reel fixes.
1. News music never played: the GitHub runner's ffmpeg (9.x) prints "[out#0/null ...]" after loudnorm's closing }, and
   newsmusic read from the last { to the end ("music skipped: Extra data: line 13 column 1 (char 264)" on every reel).
2. The spoken opening keeps a question a question (tests/test_regressions.py test_punch_line).
3. The news source back on the video: a small "செய்தி: <paper>" line under the date (reel/source360.py, config reel_source)."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "reel"))
import newsmusic as M      # noqa: E402
import source360 as S      # noqa: E402

CFG = json.loads((ROOT / "poster" / "config.json").read_text(encoding="utf-8"))

# the end of the runner's ffmpeg 9.1 log (loudnorm print_format=json): the out# line comes AFTER the closing }
RUNNER_LOG = """[Parsed_loudnorm_0 @ 0x722184002180]
{
\t"input_i" : "-21.75",
\t"input_tp" : "-18.06",
\t"input_lra" : "0.00",
\t"input_thresh" : "-31.75",
\t"output_i" : "-24.05",
\t"output_tp" : "-20.31",
\t"output_lra" : "0.00",
\t"output_thresh" : "-34.05",
\t"normalization_type" : "linear",
\t"target_offset" : "0.05"
}
[out#0/null @ 0x5cad7b87c100] video:0KiB audio:750KiB subtitle:0KiB other streams:0KiB global headers:0KiB muxing overhead: unknown
size=N/A time=00:00:02.00 bitrate=N/A speed=75.7x elapsed=0:00:00.02
"""


class LoudnormLog14Dec(unittest.TestCase):
    def test_runner_log_with_lines_after_the_block(self):
        with self.assertRaises(json.JSONDecodeError):      # the old way: from the last { to the end
            json.loads(RUNNER_LOG[RUNNER_LOG.rindex("{"):])
        d = M.loudnorm_figures(RUNNER_LOG)
        self.assertEqual((d["input_i"], d["input_tp"], d["target_offset"]), ("-21.75", "-18.06", "0.05"))

    def test_older_ffmpeg_log_and_braces_elsewhere(self):
        old = "Input #0 ... {weird} metadata\n" + RUNNER_LOG.split("[out#0")[0]      # ffmpeg 6: the block is the last thing
        self.assertEqual(M.loudnorm_figures(old)["input_i"], "-21.75")
        self.assertEqual(M.loudnorm_figures(RUNNER_LOG + "\n{x}\n")["input_i"], "-21.75")

    def test_no_block_is_a_clear_error(self):
        with self.assertRaises(ValueError):
            M.loudnorm_figures("Error opening input file")

    def test_no_old_parse_left(self):
        for f in (ROOT / "reel").glob("*.py"):
            self.assertNotIn('rindex("{")', f.read_text(encoding="utf-8"), f.name)

    @unittest.skipUnless(shutil.which("ffmpeg"), "ffmpeg not installed")
    def test_music_is_mixed_under_a_voice(self):
        with tempfile.TemporaryDirectory() as d:
            w = Path(d)
            # a voice-like track: 1.5 s of sound, 0.6 s of silence, for 8 s
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            "anoisesrc=d=8:c=pink:a=0.5,bandpass=f=900:w=1200,volume=12,volume='if(lt(mod(t,2.1),1.5),1,0)':eval=frame",
                            "-ar", "44100", "-ac", "1", str(w / "voice.wav")], check=True)
            shutil.copy(w / "voice.wav", w / "mix.wav")
            rep = M.add_music(w, 8.0, 7.0, "calm", "RN-5")
            self.assertIn("background music added", rep)
            v, m = M.levels_db(w / "voice.wav"), M.levels_db(w / "mix.wav")
            pause_v, pause_m = sum(v[165:205]) / 40, sum(m[165:205]) / 40
            self.assertLess(pause_v, -100)      # the voice is silent here ...
            self.assertGreater(pause_m, -40)      # ... and the music is heard
            self.assertAlmostEqual(M.loudness(w / "mix.wav")[0], -14, delta=1.0)


class SourceLine14Dec(unittest.TestCase):
    def test_config(self):
        self.assertIs(CFG["reel_source"], True)
        self.assertIs(CFG["reel_source_label"], True)      # poster/post.py blanks the paper name for the reel when this is false

    def test_names_from_the_link(self):
        cases = {
            "https://www.dinamalar.com/news/tamil-nadu-district-news/x/1": "தினமலர்",
            "https://www.dailythanthi.com/news/x": "தினத்தந்தி", "https://www.maalaimalar.com/x": "மாலைமலர்",
            "https://www.dinamani.com/x": "தினமணி", "https://www.dinakaran.com/x": "தினகரன்", "https://www.hindutamil.in/x": "இந்து தமிழ்",
            "https://www.vikatan.com/x": "விகடன்", "https://www.polimernews.com/x": "பாலிமர் நியூஸ்", "https://tamil.news18.com/x": "நியூஸ்18 தமிழ்",
            "https://www.puthiyathalaimurai.com/x": "புதிய தலைமுறை", "https://tamil.oneindia.com/x": "ஒன்இந்தியா தமிழ்",
            "https://tamil.abplive.com/x": "ABP நாடு", "https://www.etvbharat.com/ta/x": "ஈடிவி பாரத்", "https://tamil.tv9tamilnews.com/x": "டிவி9 தமிழ்",
            "https://covaimail.com/x": "கோவை மெயில்", "https://tamil.indianexpress.com/x": "இந்தியன் எக்ஸ்பிரஸ் தமிழ்",
            "https://m.dailythanthi.com/x": "தினத்தந்தி",
            "https://www.kovaitoday.in/news/1": "kovaitoday.in",      # unknown site: its cleaned site name
        }
        for u, n in cases.items():
            self.assertEqual(S.name_for(u), n, u)

    def test_no_line_without_a_paper(self):
        for u in ("", "own words", "owner note", "https://news.google.com/rss/articles/x", "https://www.youtube.com/watch?v=x",
                  "https://www.facebook.com/x", "https://www.instagram.com/p/x"):
            self.assertEqual(S.name_for(u), "", u)
        self.assertEqual(S.line({"source": "", "source_url": ""}, {}), "")      # owner-added news without a link

    def test_line(self):
        self.assertEqual(S.line({"source": "தினமலர்"}, {}), "செய்தி: தினமலர்")      # the name poster/post.py gives
        self.assertEqual(S.line({"source_url": "https://www.maalaimalar.com/x", "source": "தினமலர்"}, {}), "செய்தி: மாலைமலர்")
        self.assertEqual(S.line({"source_url": "https://kovaitoday.in/x", "source": ""}, {}), "செய்தி: kovaitoday.in")
        self.assertEqual(S.line({"source": "தினமலர்"}, {"reel_source": False}), "")      # switched off

    def test_reel_draws_it_in_the_header_not_on_the_end_card(self):
        src = (ROOT / "reel" / "reel4.py").read_text(encoding="utf-8")
        self.assertIn("import source360", src)
        self.assertIn('''<span class="src">' + head_icon('newspaper') + E(source360.line(spec)) + '</span>''', src)
        self.assertNotIn('class="e5">Source: ', src)
        self.assertIn("['pin','hdr','plogo'].forEach(id=>document.getElementById(id).style.opacity=live);", src)      # header hides on the end card


if __name__ == "__main__":
    unittest.main()
