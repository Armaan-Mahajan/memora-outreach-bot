"""src/teach/ is a byte-for-byte copy of memora-teaching-bot's reels/remotion/src/kit (the learning bot's look and 3D kit).
Change it there, then run tools/sync_teach.sh here. The comparison runs when the learning bot is checked out beside this repo."""
import filecmp, os, pathlib, pytest

RM = pathlib.Path(__file__).resolve().parents[1]
TEACH = RM / 'src' / 'teach'
SRC = RM.parents[2] / 'memora-teaching-bot' / 'reels' / 'remotion'
ASSETS = ['ground.jpg', 'newsreader.woff2', 'newsreader-italic.woff2', 'newsreader-OFL.txt']


def test_copy_is_complete():
    for f in ['three.tsx', 'beats.ts', 'chrome.tsx', 'math.tsx', 'index.ts', 'tokens.ts']:
        assert (TEACH / f).is_file(), f'src/teach/{f} missing: run tools/sync_teach.sh'
    for a in ASSETS:
        assert (RM / 'public' / a).is_file(), f'public/{a} missing: run tools/sync_teach.sh'


@pytest.mark.skipif(not (SRC / 'src' / 'kit').is_dir(), reason='memora-teaching-bot is not checked out beside this repo')
def test_copy_matches_learning_bot():
    a, b = SRC / 'src' / 'kit', TEACH
    names = sorted(set(os.listdir(a)) | set(os.listdir(b)))
    drift = [n for n in names if not ((a / n).is_file() and (b / n).is_file() and filecmp.cmp(a / n, b / n, shallow=False))]
    drift += [a_ for a_ in ASSETS if not filecmp.cmp(SRC / 'public' / a_, RM / 'public' / a_, shallow=False)]
    assert not drift, f'src/teach differs from the learning bot\'s kit in {drift}: run tools/sync_teach.sh'
