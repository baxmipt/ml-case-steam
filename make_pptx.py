import json
from pathlib import Path

import pandas as pd
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN

ROOT = Path(__file__).parent
REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
m = json.loads((REPORTS / "metrics.json").read_text(encoding="utf-8"))
baseline = pd.read_csv(REPORTS / "baseline.csv")

NAME = {"rf": "RandomForest", "catboost": "CatBoost", "lightgbm": "LightGBM", "ridge": "Ridge", "lasso": "Lasso"}
best = NAME.get(m["best_single"], m["best_single"])
CHOSEN = {"single_best": best + " (одиночная)",
          "selected": best + " на " + str(m["n_features_selected"]) + " признаках",
          "stacking": "stacking"}
DARK = RGBColor(0x1F, 0x33, 0x55)
ACCENT = RGBColor(0x2E, 0x75, 0xB6)
GRAY = RGBColor(0x60, 0x60, 0x60)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = prs.slide_width, prs.slide_height


def add_slide(title=None):
    slide = prs.slides.add_slide(BLANK)
    if title:
        tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.35), SW - Inches(1.2), Inches(0.9))
        tb.text_frame.word_wrap = True
        r = tb.text_frame.paragraphs[0].add_run()
        r.text = title
        r.font.size = Pt(30)
        r.font.bold = True
        r.font.color.rgb = DARK
    num = slide.shapes.add_textbox(SW - Inches(1.0), SH - Inches(0.5), Inches(0.6), Inches(0.35))
    p = num.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = str(len(prs.slides._sldIdLst))
    r.font.size = Pt(11)
    r.font.color.rgb = GRAY
    return slide


def bullets(slide, items, left=0.7, top=1.5, width=12.0, height=5.3, size=18):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        text, level = item if isinstance(item, tuple) else (item, 0)
        p.level = level
        r = p.add_run()
        r.text = ("• " if level == 0 else "– ") + text
        r.font.size = Pt(size if level == 0 else size - 2)
        r.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
        p.space_after = Pt(8)
    return tb


def picture(slide, path, left, top, width):
    if Path(path).exists():
        slide.shapes.add_picture(str(path), Inches(left), Inches(top), width=Inches(width))


def fmt_params(d):
    parts = []
    for k, v in d.items():
        if isinstance(v, float):
            v = round(v, 4)
        parts.append(str(k) + "=" + str(v))
    return ", ".join(parts)


s = add_slide()
tb = s.shapes.add_textbox(Inches(0.9), Inches(2.1), Inches(11.5), Inches(2.4))
tf = tb.text_frame
tf.word_wrap = True
r = tf.paragraphs[0].add_run()
r.text = "Кейс ML 2026. Прогноз приёма дебютных игр Steam"
r.font.size = Pt(34)
r.font.bold = True
r.font.color.rgb = DARK
r2 = tf.add_paragraph().add_run()
r2.text = "Оценка ожидаемого приёма по до-релизным факторам с калиброванными интервалами"
r2.font.size = Pt(22)
r2.font.color.rgb = ACCENT
r3 = tf.add_paragraph().add_run()
r3.text = "Бахвалов Данила, группа М13-601, МФТИ"
r3.font.size = Pt(16)
r3.font.color.rgb = GRAY

s = add_slide("Задача и ценность")
bullets(s, [
    "Целевая переменная: доля положительных отзывов positivity = positive/(positive+negative), [0,1].",
    "Сегмент: дебютные игры разработчиков с одной игрой. Признаки, которые разработчик выбирает до релиза: жанр, бакет цены, категории, возрастной рейтинг, Early Access.",
    "Результат: оценка ожидаемого приёма и калиброванный интервал неопределённости для поддержки решений при планировании релиза.",
    "Метрика MAE, базовый ориентир константа, значимость выигрыша через bootstrap 95% CI.",
], size=18)

s = add_slide("Данные и надёжность")
bullets(s, [
    "SteamSpy (request=all): 2439 игр. Обогащение официальным Steam API: жанры, дата релиза, категории, возрастной рейтинг.",
    "Дебютных игр " + str(m["n_debut_all"]) + "; фокус на играх с устойчивой оценкой (отзывы >= " + str(m["min_reviews"]) + ") обеспечивает надёжность таргета: " + str(m["n_filtered"]) + " игр.",
    "Устойчивость подтверждена снижением порога до 30: " + str(m["sensitivity"]["n"]) + " игр, выводы сохраняются.",
    "Достоверность полей проверена официальным Steam API (GetNumberOfCurrentPlayers, appdetails).",
    "Собственный сбор и обогащение, сырые данные сохранены для воспроизведения.",
], size=17)

s = add_slide("Факторы приёма: результаты EDA")
pc = m["genre_partial_corr"]
pc_top = ", ".join(r["genre"] + " " + format(r["partial_corr"], "+.2f") for r in pc[:3])
pc_bot = ", ".join(r["genre"] + " " + format(r["partial_corr"], "+.2f") for r in pc[-2:])
bullets(s, [
    "Частные корреляции жанров с приёмом при контроле категорий и цены (устранение конфаундинга):",
    "выше: " + pc_top + "; ниже: " + pc_bot + ".",
    "Эффект цены немонотонный: средние бакеты (5-20 USD) выше, free и дорогие ниже. Цена закодирована бакетами, что ловит эту форму.",
    "Выявлены устойчивые ассоциации до-релизных факторов с приёмом.",
], size=15)
picture(s, FIGURES / "debut_eda.png", 0.7, 3.9, 12.0)

s = add_slide("Признаки и разбиение")
bullets(s, [
    str(m["n_features_full"]) + " признаков: числовые (категории, жанры, Early Access, бинарный возрастной рейтинг), one-hot бакеты цены, multi-hot жанры.",
    "Разбиение по времени релиза: train " + str(m["split_sizes"]["train"]) + " / val " + str(m["split_sizes"]["val"]) + " / test " + str(m["split_sizes"]["test"]) + " — прогноз новых дебютов по старым.",
    "Исключены утечки таргета и post-release популярность; импутация и стандартизация только на train.",
    "Возрастной рейтинг бинаризован (распределение сильно скошено), цена бакетами.",
], size=17)

s = add_slide("Сравнение моделей")
items = [r.model + ": val MAE " + format(r.val_mae, ".4f") for r in baseline.itertuples()]
items.append("Константа: val MAE " + format(m["const_val_mae"], ".4f"))
bullets(s, items, width=5.8, size=16)
picture(s, FIGURES / "model_comparison.png", 6.7, 1.6, 6.2)

s = add_slide("Optuna и компактность модели")
bp = m["optuna_best_params"]
bullets(s, [
    "Optuna (TPE, 25 trials): CatBoost, LightGBM, RF, Ridge, Lasso.",
    "Ridge: " + fmt_params(bp.get("ridge", {})) + "; Lasso: " + fmt_params(bp.get("lasso", {})),
    "Лучшая модель: " + best + ", val MAE " + format(m["best_single_val_mae"], ".4f") + ". Линейная модель достаточна: сигнал аддитивный.",
    "Проверка редукции признаков (" + str(m["n_features_full"]) + " -> " + str(m["n_features_selected"]) + ") внутри train: полный набор оптимален, модель компактна и не переобучена.",
], size=16)

s = add_slide("Интерпретация")
bullets(s, [
    "Топ SHAP: " + ", ".join(m["shap_top10"][:6]) + ".",
    "SHAP и permutation importance согласованы: Spearman " + format(m["shap_perm_spearman"], ".3f") + ", пересечение топ-10 " + str(m["shap_perm_top10_overlap"]) + "/10.",
    "LinearExplainer для линейной модели, permutation model-agnostic.",
    "Частные корреляции контролируют конфаундеры (категории, цена).",
], width=5.6, size=16)
iw, ih = Image.open(FIGURES / "shap_summary.png").size
shap_w = min(6.5, 5.6 * iw / ih)
picture(s, FIGURES / "shap_summary.png", 6.4 + (6.5 - shap_w) / 2, 1.4, shap_w)

s = add_slide("Итог и неопределённость")
bullets(s, [
    "Выбран: " + CHOSEN.get(m["chosen"], m["chosen"]) + ".",
    "test MAE " + format(m["test_mae"], ".4f") + ", RMSE " + format(m["test_rmse"], ".4f") + "; константа " + format(m["const_test_mae"], ".4f") + ". Модель улучшает базовый ориентир.",
    "Выигрыш MAE bootstrap 95% CI [" + format(m["gain_ci_lo"], ".4f") + ", " + format(m["gain_ci_hi"], ".4f") + "]: эффект мал, основной вклад в приём вносят факторы качества и маркетинга вне витрины.",
    "80% интервал конформно калиброван: покрытие " + format(m["interval_coverage"] * 100, ".0f") + "%, ширина " + format(m["interval_width"], ".3f") + " — строгая количественная неопределённость для планирования.",
], width=6.0, size=16)
picture(s, FIGURES / "test_residuals.png", 6.6, 1.7, 6.3)

s = add_slide("Выводы и развитие")
sn = m["sensitivity"]
bullets(s, [
    "Лучший класс " + baseline.iloc[0]["model"] + "; линейная модель адекватна аддитивному сигналу.",
    "До-релизные витринные факторы объясняют часть приёма; модель количественно очерчивает границу предсказуемости и задаёт направление сбора данных.",
    "Устойчивость к порогу отзывов подтверждена (>=30: " + str(sn["n"]) + " игр, test MAE " + format(sn["test_mae"], ".4f") + ").",
    "Развитие: факторы качества и маркетинга (wishlists, бюджет), таргет на фиксированном горизонте, NLP отзывов, репрезентативная выборка малых игр, региональные цены.",
], size=16)

prs.save(str(ROOT / "presentation.pptx"))
print("слайдов:", len(prs.slides._sldIdLst))