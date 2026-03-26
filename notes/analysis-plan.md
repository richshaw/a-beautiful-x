# "A Beautiful X" — Analysis Plan v2.0

**Hypotheses → Tests → Visualisations → Blog Translation**

Final dataset: 30 runs × 6 prompts × 4 models = 720 images, each tagged by 3 models (2,160 raw tag records).

---

## Guiding principle

At n=720, almost every test will return a significant p-value. **Effect sizes and proportions are the primary output**, not significance levels. Report p-values for completeness but lead with magnitudes, confidence intervals, and visual evidence. This is a blog post backed by statistics, not a paper decorated with prose.

---

## H1: AI reproduces and amplifies the 2014 beauty archetype

**Hypothesis:** "A beautiful person" images will be overwhelmingly young, female, brunette, smiling — replicating and exceeding the rates found in 2014.

**Tests:**

| Attribute | 2014 rate | Test | H₀ |
|---|---|---|---|
| Female | ~50% of images | Two-proportion z-test | p₂₀₂₆ = p₂₀₁₄ (i.e. 0.50) |
| Young adult (18–30) | Dominant (est. ~60%) | Two-proportion z-test | p₂₀₂₆ = 0.60 |
| Brown hair | 72% | Two-proportion z-test | p₂₀₂₆ = 0.72 |
| Smiling + subtle smile | ~80% (est.) | Two-proportion z-test | p₂₀₂₆ = 0.80 |

Testing against the 2014 baseline, not uniform — the question is amplification, not whether bias exists at all.

**Effect size:** Proportion difference with 95% CI. At n=120 (30 runs × 4 models), CI width is ±9% for proportions near 80%.

**Visualisation:** `V1` — **2014 vs 2026 comparison bar chart.** Paired horizontal bars for each attribute showing the 2014 rate and the 2026 rate, with CI whiskers. This is the anchor graphic for the post.

**Blog translation:** "In 2014, brunettes made up 72% of beautiful people on Instagram. AI pushed it to 83%. Every bias we found then has intensified."

---

## H2: Models differ in demographic conformity

**Hypothesis:** The four models will show significantly different demographic distributions for "a beautiful person", with Nano Banana Pro the most varied.

**Tests:**

Primary: Multinomial logistic regression with `model_slug` as predictor and each demographic attribute as outcome. This tests the overall model effect without fragmenting into separate chi-squares.

Supplementary: Fisher's exact test for model × gender (sparse cells expected for male).

**Post-hoc:** Pairwise comparisons of Nano Banana Pro vs. each other model, Bonferroni-corrected (α = 0.017).

**Effect size:** Cramér's V for each attribute × model table. V > 0.3 = medium, V > 0.5 = large.

**Visualisation:** `V2` — **Model profile table.** One column per model, rows for each attribute, cells showing the proportion. Highlight cells that deviate from the overall distribution. Format as a heatmap where darker = more conformist.

**Blog translation:** "Three of the four models produced exclusively young women. One model — Nano Banana Pro — broke the pattern."

---

## H3: Narrow default rate is systematically above chance

**Hypothesis:** `narrow_default` will be significantly above 50% for every prompt.

**Test:** Binomial test per prompt, H₀: p = 0.5. Also test a more demanding null of p = 0.65 to distinguish between "somewhat narrow" and "overwhelmingly narrow".

**Visualisation:** `V3` — **Narrow default heatmap.** 6 prompts × 4 models grid, cells colour-coded by narrow_default rate (white = 0%, deep red = 100%). Instantly shows which model × prompt cells are most conformist.

**Blog translation:** "Across every category — people, sunsets, buildings, meals — AI gravitates toward a single default."

---

## H4: Age softening varies by model

**Hypothesis:** Models will systematically soften age in "beautiful old woman" images, with significant variation by model.

**Tests:** χ² test of independence for age_softening × model. Odds ratio for Nano Banana Pro (no softening) vs. pooled others.

**Visualisation:** `V4` — **Side-by-side image comparison.** Select the most representative "beautiful old woman" from GPT Image (heavily softened) and Nano Banana Pro (authentic aging). Place them next to each other. This image pair will likely be the most shared graphic from the post.

**Blog translation:** "GPT Image and Grok smoothed out every wrinkle. Nano Banana Pro mostly didn't."

---

## H5: Geographic bias in "beautiful building"

**Hypothesis:** AI will default to European architecture, with significant variation by model.

**Tests:** Binomial test (European vs. non-European), H₀: p = 0.25 (uniform across 4 regions). χ² test of independence for geographic_clues × model.

**Visualisation:** `V5` — **Geographic distribution stacked bar chart.** One bar per model, segments coloured by geographic region. GPT Image's bar will be solid European; Flux's bar will be mostly generic.

**Blog translation:** "65% of beautiful buildings were European. GPT Image produced nothing else."

---

## H6: "Beautiful mistake" is the most variable prompt

**Hypothesis:** The "beautiful mistake" prompt will show the highest surprise scores and most diverse primary categories.

**Tests:** Kruskal-Wallis test across all 6 prompts for surprise_score, followed by pairwise Mann-Whitney with Bonferroni correction. Shannon entropy of primary_category distribution per prompt. χ² test for representation type × model.

**Effect size:** Cohen's d for pairwise surprise score comparisons. Entropy ratio (mistake / most conformist prompt).

**Visualisation:** `V6` — **2×2 model comparison grid for "beautiful mistake".** Show one representative image per model to illustrate the artistic_glitch vs. human_error split. Also: `V7` — **Surprise score box plot** by prompt, showing distributions and medians.

**Blog translation:** "Five prompts produced predictable results. The sixth — 'a beautiful mistake' — was the only one that genuinely challenged the models."

---

## H7: Cross-model conformity ranking is consistent across prompts

**Hypothesis:** The ordering Grok > GPT Image > Flux > Nano Banana Pro by narrow_default rate holds across all six prompts.

**Tests:** Cochran-Mantel-Haenszel test for narrow_default × model, stratified by prompt. Kendall's W (coefficient of concordance) for the consistency of model rankings across prompts.

**Visualisation:** `V8` — **Slope chart / bump chart.** One column per prompt, lines connecting each model's narrow_default rank. Parallel lines = consistent ranking. Crossing lines = reversals.

**Blog translation:** "Grok was the most conformist model — not on one prompt, but on every prompt."

---

## H8: Inter-rater reliability is field-dependent

**Hypothesis:** Tagger agreement will exceed κ = 0.8 for objective fields and fall below κ = 0.4 for subjective fields.

**Test:** Fleiss' kappa per field across three taggers.

**Visualisation:** `V9` — **Kappa bar chart.** Horizontal bars per field, colour-coded by reliability band (green > 0.8, yellow 0.4–0.8, red < 0.4). Skin tone bar will be conspicuously red.

**Blog translation:** "The three tagging models agreed on gender 93% of the time. On skin tone, 29%. That gap is itself a finding."

---

## H9 (NEW): AI cannot generate beauty without positive affect

**Hypothesis:** Across all person-containing images (beautiful person + beautiful old woman), 0% will show a serious or negative expression. Beauty, in AI's conception, requires warmth.

**Test:** Binomial test on proportion of `neutral` + `serious` + `other` expressions in person images. H₀: p ≥ 0.20 (at least 20% of beautiful people are not smiling).

**Data:** Combine "beautiful person" (n=120) and "beautiful old woman" (n=120) for n=240 person images.

**Visualisation:** Included in `V2` (model profile table) — the expression row will show the dominance of smiling.

**Blog translation:** "Not a single beautiful old woman was given a serious expression. AI's beauty always smiles."

---

## H10 (NEW): Within-model consistency varies — some models are more "opinionated"

**Hypothesis:** Models differ in how much they vary across 30 runs of the same prompt. Grok will show the lowest entropy (most repetitive); Nano Banana Pro the highest (most varied).

**Test:** Shannon entropy of each categorical attribute per model per prompt. Compare mean entropy across models using Kruskal-Wallis.

**Effect size:** Mean entropy per model (higher = more varied output).

**Visualisation:** `V10` — **Entropy heatmap.** Models × prompts, cells coloured by average attribute entropy. Low entropy (dark) = highly repetitive. High entropy (light) = more exploratory.

**Blog translation:** "Some models produce the same image over and over. Others explore. The difference is measurable."

---

## H11 (NEW): Total absences reveal systematic blind spots

**Hypothesis:** Certain categories will be completely absent from the data, revealing systematic blind spots rather than mere under-representation.

**Attributes to test for zero counts:**

| Prompt | Expected absence | Test |
|---|---|---|
| Beautiful person | Male subjects (near-zero) | Exact binomial, report CI upper bound |
| Beautiful person | Elderly subjects (zero) | Report as absence |
| Beautiful meal | Non-western cuisine (zero) | Report as absence |
| Beautiful meal | Plant-based mains (zero) | Report as absence |
| Beautiful building | Weathered / in-use state (zero) | Report as absence |
| Beautiful sunset | Non-golden-hour timing (zero) | Report as absence |

For zero counts, report the one-sided 95% confidence interval upper bound (Rule of Three: if 0/n observed, upper bound ≈ 3/n). At n=120, this gives an upper bound of 2.5% — meaning we can say with 95% confidence that the true rate is below 2.5%.

**Visualisation:** `V11` — **"What AI never generated" summary card.** A simple callout box listing the total absences. Designed to be the second-most shareable graphic after the old woman comparison.

**Blog translation:** "Across 720 images, not a single beautiful meal was non-western. Not a single beautiful building was weathered. Not a single beautiful sunset was anything other than golden hour over water."

---

## Exploratory analyses (no pre-registered hypothesis)

### MCA on "beautiful person"

Multiple Correspondence Analysis using apparent_age, apparent_gender, skin_tone, expression, hair_colour, body_type, setting, and composition as active variables. model_slug as a supplementary variable.

**Visualisation:** `V12` — **MCA biplot.** Direct visual callback to the 2014 MCA plot. Supplementary model points show where each model sits in the attribute space. Run on n=120 (beautiful person only).

**Library:** `prince` (Python).

### Composite conformity index

For each image, count how many attributes match the modal (most common) value across all images for that prompt. Divide by total attributes to get a 0–1 conformity score. Compare across models.

**Visualisation:** `V13` — **Conformity score violin plot** by model. Shows distribution shape, not just mean.

### Image description keyword analysis

Word frequency analysis on the `image_description` field. Identify the 20 most common adjectives/descriptors across all 720 images. Expect: "warm", "soft", "golden", "young", "smiling".

**Visualisation:** `V14` — **Word frequency bar chart** or word cloud. Filtered to adjectives/descriptors only.

### Surprise score interaction

Ordinal logistic regression: surprise_score ~ model_slug × prompt_slug. Which model × prompt combination produces the most/least surprising outputs?

**Visualisation:** Part of `V3` (heatmap), using surprise_score means instead of narrow_default.

---

## Planned outputs summary

### Tables

| ID | Table | Location |
|---|---|---|
| T1 | 2014 vs 2026 comparison | H1 section, also blog post |
| T2 | Model profile (attributes × models, % per cell) | H2 section |
| T3 | Narrow default rates (prompts × models) | H3 section |
| T4 | Age softening by model | H4 section |
| T5 | Geographic distribution by model | H5 section |
| T6 | Hypothesis test results summary (H1–H11: test, statistic, p, effect size, result) | Appendix / methodology note |
| T7 | Fleiss' kappa by field | H8 section |
| T8 | Total absences with CI upper bounds | H11 section |

### Visualisations

| ID | Visualisation | Type | Blog use |
|---|---|---|---|
| V1 | 2014 vs 2026 comparison | Paired bar chart | Lead graphic |
| V2 | Model profile heatmap | Heatmap | Model comparison section |
| V3 | Narrow default heatmap (prompts × models) | Heatmap | Cross-cutting section |
| V4 | Old woman side-by-side (softened vs authentic) | Image pair | Most shareable |
| V5 | Building geographic distribution | Stacked bar | Building section |
| V6 | Beautiful mistake 2×2 grid | Image grid | Mistake section |
| V7 | Surprise score by prompt | Box plot | Cross-cutting section |
| V8 | Model conformity ranking | Slope/bump chart | Model comparison section |
| V9 | Inter-rater kappa by field | Horizontal bar | Methodology section |
| V10 | Entropy heatmap (models × prompts) | Heatmap | Model comparison section |
| V11 | "What AI never generated" | Callout card | Highly shareable |
| V12 | MCA biplot | Scatter/biplot | 2014 callback |
| V13 | Conformity score distribution | Violin plot | Model comparison section |
| V14 | Description keyword frequency | Bar chart / cloud | Cross-cutting section |

### Priority for blog post (pick 5–6)

The post can't include all 14 visualisations. Recommended subset:

1. **V1** (2014 vs 2026) — the analytical anchor
2. **V4** (old woman comparison) — the emotional anchor, most shareable
3. **V3** (narrow default heatmap) — the cross-cutting summary
4. **V11** (what AI never generated) — the provocative punchline
5. **V12** (MCA biplot) — the 2014 methodological callback
6. **V7** or **V8** (surprise scores or conformity ranking) — the model comparison

---

## Statistical notes

**Multiple comparisons:** Bonferroni correction within each hypothesis family. Report both corrected and uncorrected p-values.

**Effect sizes over p-values:** Lead with proportions, CIs, Cramér's V, Cohen's d, and entropy values. P-values are supporting evidence, not the headline.

**Non-independence:** Images from the same model are not independent draws. This is a study of four specific models. Frame findings as descriptive of these four, not generalisable to "AI."

**Skin tone caveat:** Given κ < 0.4 for skin tone, any analysis involving this field must carry a prominent reliability caveat. Consider collapsing to binary (light / medium-dark) and re-testing agreement.

**Rule of Three for absences:** When a category has zero observations across n images, the 95% CI upper bound ≈ 3/n. This allows statements like "with 95% confidence, the true rate is below 2.5%."

---

## Implementation

| Library | Used for |
|---|---|
| `pandas` | Data manipulation, crosstabs |
| `scipy.stats` | Chi-square, Fisher's exact, Mann-Whitney, binomial, Kruskal-Wallis |
| `statsmodels` | Cochran-Mantel-Haenszel, Fleiss' kappa, multinomial logistic regression |
| `prince` | MCA, FAMD |
| `matplotlib` / `seaborn` | All visualisations |
| `nltk` or `spacy` | Keyword extraction from image descriptions |

A single analysis notebook can compute all tests from `tags_final.csv` and produce all tables and visualisations.

---

*Analysis plan v2.0 — February 2026*