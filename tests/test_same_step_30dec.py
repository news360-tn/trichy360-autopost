"""30 Dec: Coimbatore RN-1645 and RN-1646 told the same step of one murder case (the police custody ended a day early) from two papers, 90 minutes
apart. A case in the news every day has no rare words left, so the newer headline is compared with what the earlier story already told.
A new step of the case (arrest, commission's order, verdict), another town, other numbers and a power cut stay separate news."""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "research_free"), os.path.join(ROOT, "poster")]
import freshness as F  # noqa: E402
import post  # noqa: E402

H1 = "கோவை சுவாதி கொலை வழக்கு: சஞ்சயின் போலீஸ் காவல் ஒருநாள் முன்னதாகவே நிறைவு"
S1 = ("கோவையில் ஐ.டி. ஊழியர் சுவாதி கொலை வழக்கில் கைதான சஞ்சயின் போலீஸ் காவல் ஒருநாள் முன்னதாகவே நிறைவடைந்தது. நீதிமன்றம் வழங்கிய 3 நாள் காவல் காலத்தில், "
      "விசாரணை முடிவடைந்ததால் டிசம்பர் 29ஆம் தேதி மீண்டும் நீதிமன்றத்தில் ஆஜர்படுத்தப்பட்டார்.")
H2 = "கோவையில் ஐடி ஊழியர் சுவாதி கொலை வழக்கு: சஞ்சய்யிடம் 2 நாளில் விசாரணை நிறைவு, நீதிமன்றத்தில் ஆஜர்"


class SameStep(unittest.TestCase):
    def test_the_second_papers_copy_is_the_same_news(self):
        self.assertTrue(F.same_step(H1, S1, H2))
        self.assertTrue(F.same_step("ஸ்ரீரங்கம் கோவிலில் வைகுண்ட ஏகாதசி விழா: 20 ஆம் தேதி அதிகாலை 5.15 மணிக்கு சொர்க்கவாசல் திறப்பு", "",
                                    "ஸ்ரீரங்கத்தில் டிசம்பர் 20 சொர்க்கவாசல் திறப்பு: அதிகாலை 5.15 மணிக்கு"))

    def test_a_new_step_is_news(self):
        for h in ("கோவை சுவாதி கொலை வழக்கு: பாரபட்சமின்றி விசாரணை நடத்த தேசிய மகளிர் ஆணையம் உத்தரவு",
                  "கோவை சுவாதி கொலை வழக்கு: சஞ்சய்க்கு ஜாமீன் மறுத்து நீதிமன்றம் உத்தரவு",
                  "கோவை சுவாதி கொலை வழக்கு: சஞ்சயின் நண்பர் கைது, போலீஸ் காவலில் விசாரணை"):
            self.assertFalse(F.same_step(H1, S1.replace("கைதான", ""), h), h)

    def test_other_news_of_the_same_kind(self):
        for a, b in (("நாமக்கல் மண்டலத்தில் முட்டை கொள்முதல் விலை 10 காசு உயர்வு: ரூ.5.85", "நாமக்கல்லில் முட்டை விலை 8 நாட்களில் 70 காசு உயர்வு: ஒரு முட்டை ரூ.6.05"),
                     ("கோவையில் நாளை மின்தடை: சரவணம்பட்டி பகுதிகளில் மின்சாரம் நிறுத்தம்", "கோவையில் நாளை மின்தடை: சரவணம்பட்டி பகுதிகளில் மின்சாரம் நிறுத்தம் அறிவிப்பு"),
                     ("லாரி மோதி 2 பேர் பலி: போலீசார் விசாரணை", "லாரி மோதி 3 பேர் பலி: போலீசார் விசாரணை"),
                     ("ஓமலூரில் அதிமுக ஆர்ப்பாட்டம்: தொகுதி மறுவரையறைக்கு எதிராக கோஷம்", "ஓமலூரில் தொகுதி மறுவரையறைக்கு எதிராக வி.சி.க. ஆர்ப்பாட்டம்"),
                     ("பள்ளியில் பெண் குழந்தைகள் பாதுகாப்பு விழிப்புணர்வு: சாலை விதிகள் விளக்கம்", "பள்ளியில் சாலை பாதுகாப்பு விழிப்புணர்வு"),
                     ("முதியோர் மருத்துவ காப்பீட்டு புதிய திட்டம்: முதல்வர் விஜய் தொடங்கி வைத்தார்", "முதியோர் மருத்துவ காப்பீட்டு புதிய திட்டம்: முதல்வர் விஜய் மீது தமிழிசை விமர்சனம்")):
            self.assertFalse(F.same_step(a, b, b), b)

    def test_posting_and_parallel_jobs_use_it(self):
        row = {"story_id": "RN-2", "headline_ta": H2, "headline_en": "", "caption": "", "reel_script": "", "slides_spec": "{}"}
        now = post.datetime.now(post.timezone.utc)
        recent = lambda days: [((now - post.timedelta(days=days)).isoformat(), H1 + "\n" + S1)]
        self.assertTrue(post.ig_duplicate(row, "x", recent(0)))
        self.assertFalse(post.ig_duplicate(row, "x", recent(5)))
        one = dict(row, story_id="RN-1", headline_ta=H1, reel_script=S1)
        self.assertTrue(post.same_news_this_run(one, dict(row, reel_script=S1[:120])))

    def test_the_writer_does_not_file_it_again(self):
        import collect
        old = {"story_id": "RN-1", "headline_ta": H1, "reel_script": S1, "source": "https://a.example/1",
               "researched": collect.datetime.datetime.now(F.IST).date().isoformat()}
        art = {"url": "https://b.example/2", "title": H2, "text": "", "published": ""}
        new = "சிங்காநல்லூர் ஐடி ஊழியர் சுவாதி வழக்கில் தேவையான ஆதாரங்கள் திரட்டப்பட்டதால் விசாரணை முன்கூட்டியே முடிந்தது."
        self.assertTrue(collect.is_dup(art, {"tamil_headline": H2, "reel_script": new}, [old]))
        self.assertFalse(collect.is_dup(art, {"tamil_headline": "கோவை சுவாதி கொலை வழக்கு: விசாரணை நடத்த தேசிய மகளிர் ஆணையம் உத்தரவு", "reel_script": new}, [old]))


if __name__ == "__main__":
    unittest.main()
