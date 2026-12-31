"""owner 31 Dec: Madurai 360 posted 'திருநெல்வேலி அரசு நிகழ்ச்சியில் பெண் போலீசார் உணவு ...' - our own headline names only another district's town"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "poster"), str(ROOT / "research_free")]
import pcnews  # noqa: E402
import pcpages  # noqa: E402


def far(page, head, script):
    return pcnews.told_elsewhere(page, pcpages.cfg()["pages"][page], {"headline_ta": head, "reel_script": script})


def test_another_districts_news_is_held():
    assert far("madurai", "திருநெல்வேலி அரசு நிகழ்ச்சியில் பெண் போலீசார் உணவு சாப்பிட்ட விவகாரத்தில் ஐ.ஜி. விளக்கம்",
               "திருநெல்வேலி அரசு நிகழ்ச்சியில் பெண் போலீசார் உணவு சாப்பிட்ட விவகாரத்தில் தென்மண்டல ஐ.ஜி. விளக்கம் அளித்துள்ளார். புகைப்படம் வைரலானது.") == "திருநெல்வேலி"
    assert far("madurai", "பெருந்துறை சக்தி மசாலா நிறுவனத்தின் பிறந்தநாள் விழா", "பெருந்துறையில் சக்தி மசாலா நிறுவனத்தின் பிறந்தநாள் விழா நடைபெற்றது.")
    assert far("ranipet", "திருத்தணியில் ஆட்டோ ஓட்டுநரை தாக்கிய 5 பேர் மீது வழக்கு", "திருத்தணியில் ஆட்டோ ஓட்டுநர் மீது தாக்குதல் நடத்தப்பட்டுள்ளது.")


def test_our_own_news_stays():
    assert not far("madurai", "மதுரையில் பெண் போலீசாருக்கு முகாம்", "மதுரையில் முகாம் நடந்தது.")
    assert not far("madurai", "திருநெல்வேலி ரயிலில் நகை திருடியவர் கைது", "மதுரை ரயில் நிலையத்தில் போலீசார் அவரை பிடித்தனர். விசாரணை நடக்கிறது.")
    assert not far("kallakurichi", "பொங்கல் பரிசு தொகுப்பு வழங்கும் பணி தீவிரம்", "பொங்கல் பரிசு தொகுப்பு வழங்கும் பணி தீவிரமாக நடக்கிறது.")
