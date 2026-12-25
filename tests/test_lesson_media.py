import os
from agrisense.services.lab_content import LABS
from agrisense.services import lesson_media as M
from agrisense.services.lesson_figures import F

STATIC = os.path.join(os.path.dirname(__file__), "..", "agrisense", "static", "img")


def test_every_lesson_has_science_with_a_figure():
    for code, lab in LABS.items():
        sci = lab.get("science")
        assert sci and sci["title"] and sci["text"], code
        assert sci["figs"], code


def test_step_figures_exist_and_fit_the_steps():
    for code, steps in M.STEPS.items():
        assert code in LABS, code
        for n, keys in steps.items():
            assert 1 <= n <= len(LABS[code]["steps"]), (code, n)
            for k in keys:
                assert k in F, (code, k)
    for k, (path, cap) in F.items():
        assert os.path.exists(os.path.join(STATIC, path)), path
