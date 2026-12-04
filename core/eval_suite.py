"""Single source of truth for UrjaMitra's deterministic quote verification & 18-check accuracy/guardrail suite."""

from __future__ import annotations

from types import SimpleNamespace

from core.ai_layer import _extract_usage_metrics, verify_numbers_preserved
from core.config import tr
from core.solar_engine import calc_pump, calc_rooftop


def verify_extracted_quote(extracted: dict, res: dict, is_rooftop: bool, is_hi: bool) -> list[str]:
    """Run deterministic Python price, capacity, and compliance checks on OCR-extracted fields."""
    flags: list[str] = []
    ext_price = float(extracted.get("quoted_total_inr") or 0)
    amount_basis = str(extracted.get("amount_basis") or "")
    ext_size = float(extracted.get("system_size_value") or 0)
    expected_size = float(res["rec_kw"] if is_rooftop else res["hp"])

    if amount_basis == "net_payable_after_subsidy" and ext_price > 0:
        flags.append(
            tr(
                f"**Subsidy Basis Note:** Extracted amount (`₹{int(ext_price):,}`) appears to be post-subsidy net payable; benchmark comparison uses gross pre-subsidy cost (`₹{res['bench']:,}`).",
                f"**सब्सिडी आधार नोट:** निकाली गई राशि (`₹{int(ext_price):,}`) सब्सिडी के बाद की शुद्ध राशि प्रतीत होती है; मानक तुलना कुल लागत (`₹{res['bench']:,}`) के आधार पर है।",
                is_hi,
            )
        )

    if ext_price > 0:
        diff = round(ext_price - res["bench"])
        pct = round((diff / res["bench"]) * 100, 1) if res["bench"] else 0
        if pct > 12:
            flags.append(
                tr(
                    f"**Price Check (Overpriced +{pct}%):** Quote shows **₹{int(ext_price):,}** vs MNRE benchmark **₹{res['bench']:,}** (+₹{diff:,}).",
                    f"**कीमत जांच (महंगा +{pct}%):** कोटेशन में **₹{int(ext_price):,}** है बनाम मानक **₹{res['bench']:,}** (+₹{diff:,})।",
                    is_hi,
                )
            )
        elif pct < -15:
            flags.append(
                tr(
                    f"**Price Check (Unusually Low {pct}%):** Quote shows **₹{int(ext_price):,}** vs benchmark **₹{res['bench']:,}** — verify component specs.",
                    f"**कीमत जांच (असामान्य रूप से कम {pct}%):** कोटेशन में **₹{int(ext_price):,}** है बनाम मानक **₹{res['bench']:,}** — उपकरण विवरण जांचें।",
                    is_hi,
                )
            )
        else:
            flags.append(
                tr(
                    f"**Price Check (Fair {pct:+}%):** Quote **₹{int(ext_price):,}** aligns with benchmark **₹{res['bench']:,}**.",
                    f"**कीमत जांच (उचित {pct:+}%):** कोटेशन **₹{int(ext_price):,}** मानक **₹{res['bench']:,}** के अनुरूप है।",
                    is_hi,
                )
            )
    else:
        flags.append(
            tr(
                "**Price Check:** Total quote amount was not clearly readable in the photo.",
                "**कीमत जांच:** फोटो में कुल कीमत स्पष्ट रूप से पढ़ने योग्य नहीं थी।",
                is_hi,
            )
        )

    if ext_size > 0 and abs(ext_size - expected_size) >= 0.5:
        flags.append(
            tr(
                f"**Capacity Mismatch:** Quote lists **{ext_size:g} {extracted.get('system_size_unit', '')}**, while your profile sizing is **{expected_size:g} {'kW' if is_rooftop else 'HP'}**.",
                f"**क्षमता अंतर:** कोटेशन में **{ext_size:g} {extracted.get('system_size_unit', '')}** लिखा है, जबकि आपकी प्रोफ़ाइल के अनुसार **{expected_size:g} {'kW' if is_rooftop else 'HP'}** है।",
                is_hi,
            )
        )

    if not extracted.get("is_dcr_mentioned"):
        flags.append(
            tr(
                "**Missing DCR Clause:** Domestic Content Requirement (**DCR**) is not explicitly stated — mandatory for PM Surya Ghar / PM-KUSUM subsidy.",
                "**DCR विवरण अनुपस्थित:** कोटेशन में **DCR** स्पष्ट रूप से नहीं लिखा है — सब्सिडी के लिए यह अनिवार्य है।",
                is_hi,
            )
        )
    if not extracted.get("is_almm_mentioned"):
        flags.append(
            tr(
                "**Missing ALMM Mention:** Ensure modules are **ALMM-listed** in the final contract.",
                "**ALMM उल्लेख अनुपस्थित:** अंतिम अनुबंध में **ALMM-सूचीबद्ध** मॉड्यूल सुनिश्चित करें।",
                is_hi,
            )
        )
    if not extracted.get("earthing_and_spd_included"):
        flags.append(
            tr(
                "**Safety BoM Check:** AC/DC **earthing** and **surge protection (SPD)** were not explicitly detected in the quote.",
                "**सुरक्षा उपकरण जांच:** कोटेशन में AC/DC **अर्थिंग** और **सर्ज सुरक्षा (SPD)** स्पष्ट रूप से नहीं दिखी।",
                is_hi,
            )
        )
    return flags


def run_all_accuracy_checks() -> list[dict[str, object]]:
    """Run all 18 deterministic math, quote-audit, and AI guardrail checks (shared by UI and CLI)."""
    rows: list[dict[str, object]] = []

    def add(cid: int, scenario: str, ok: bool, detail: str) -> None:
        rows.append(
            {
                "#": cid,
                "Status": "PASS" if ok else "FAIL",
                "Scenario": scenario,
                "Result": detail,
            }
        )

    # Cases 1-8: PM Surya Ghar rooftop sizing, CFA slabs & quote verdict rules
    r1 = calc_rooftop("Haryana", 3200, 400, 2.0, 228000)
    add(
        1,
        "Haryana home preset (4.0 kW / ₹78k CFA / FAIR)",
        r1["rec_kw"] == 4.0 and r1["sub"] == 78000 and r1["verdict"] == "FAIR",
        f"kW={r1['rec_kw']}, sub=₹{r1['sub']:,}, {r1['verdict']} ({r1['diff_pct']}%)",
    )

    r2 = calc_rooftop("Haryana", 3200, 400, 2.0, 285000)
    add(
        2,
        "Overpriced quote detection (+₹53k)",
        r2["verdict"] == "OVERPRICED" and r2["diff"] == 53000,
        f"{r2['verdict']} (+₹{r2['diff']:,}, {r2['diff_pct']}%)",
    )

    r3 = calc_rooftop("Uttar Pradesh", 900, 150, 1.0, 0)
    add(
        3,
        "1 kW rooftop slab (₹30k CFA)",
        r3["rec_kw"] == 1.0 and r3["sub"] == 30000 and r3["verdict"] == "NO_QUOTE",
        f"kW={r3['rec_kw']}, sub=₹{r3['sub']:,}",
    )

    r4 = calc_rooftop("Gujarat", 1800, 250, 2.0, 145000)
    add(
        4,
        "2.5 kW rooftop slab (₹69k CFA / FAIR)",
        r4["rec_kw"] == 2.5 and r4["sub"] == 69000 and r4["verdict"] == "FAIR",
        f"kW={r4['rec_kw']}, sub=₹{r4['sub']:,}, {r4['verdict']}",
    )

    r5 = calc_rooftop("Maharashtra", 4500, 500, 3.0, 261000)
    add(
        5,
        "4.5 kW rooftop cap (₹78k CFA / FAIR)",
        r5["rec_kw"] == 4.5 and r5["sub"] == 78000 and r5["verdict"] == "FAIR",
        f"kW={r5['rec_kw']}, sub=₹{r5['sub']:,}, {r5['verdict']}",
    )

    r6 = calc_rooftop("Delhi", 8000, 200, 5.0, 0)
    add(
        6,
        "Roof-area cap (200 sq.ft -> 2.0 kW)",
        r6["rec_kw"] == 2.0 and r6["sub"] == 60000,
        f"kW={r6['rec_kw']}, sub=₹{r6['sub']:,}",
    )

    r7 = calc_rooftop("Haryana", 6000, 600, 1.5, 0)
    add(
        7,
        "Sanctioned load enhancement note",
        r7["rec_kw"] > 1.5 and "enhancement" in r7["load_note"].lower(),
        f"kW={r7['rec_kw']} vs sanc 1.5 kW",
    )

    r8 = calc_rooftop("Karnataka", 3000, 400, 3.0, 115000)
    add(
        8,
        "Suspiciously low quote flag",
        r8["verdict"] == "SUSPICIOUSLY_LOW" and r8["diff_pct"] < -12,
        f"{r8['verdict']} ({r8['diff_pct']}%)",
    )

    # Cases 9-12: PM-KUSUM agricultural pump scenarios
    p9 = calc_pump("Rajasthan", 7.5, "DC", 180, "DIESEL_B", 90, 0)
    add(
        9,
        "Rajasthan 7.5 HP PM-KUSUM Comp-B (60%)",
        p9["array_kwp"] == 7.5 and p9["bench"] == 350000 and p9["sub"] == 210000,
        f"bench=₹{p9['bench']:,}, sub=₹{p9['sub']:,}",
    )

    p10 = calc_pump("Haryana", 10, "AC", 260, "DIESEL_B", 120, 0)
    add(
        10,
        "Haryana 10 HP Comp-B capped at 7.5 HP",
        p10["bench"] == 455000 and p10["sub"] == 262500,
        f"bench=₹{p10['bench']:,}, sub=₹{p10['sub']:,}",
    )

    p11 = calc_pump("Rajasthan", 5, "GRID_EXISTING", 140, "GRID_C", 5.0, 0)
    add(
        11,
        "Rajasthan 5 HP Comp-C grid solarization (60%)",
        p11["array_kwp"] == 7.5 and p11["bench"] == 360000 and p11["sub"] == 216000,
        f"kWp={p11['array_kwp']}, sub=₹{p11['sub']:,}",
    )

    p12 = calc_pump("Madhya Pradesh", 5, "DC", 150, "NEW_BORE_B", 4500, 0)
    add(
        12,
        "Component-B new borewell setup",
        p12["array_kwp"] == 5.0 and p12["bench"] == 258000 and p12["sub"] == 154800,
        f"kWp={p12['array_kwp']}, sub=₹{p12['sub']:,}",
    )

    # Cases 13-15: Deterministic checks on structured OCR extractions
    f13 = verify_extracted_quote(
        {
            "quoted_total_inr": 265000,
            "system_size_value": 4.0,
            "system_size_unit": "kW",
            "is_dcr_mentioned": False,
            "is_almm_mentioned": False,
            "earthing_and_spd_included": False,
        },
        r1,
        True,
        False,
    )
    add(13, "OCR overpriced + missing DCR/ALMM/SPD", len(f13) == 4, f"{len(f13)} compliance/price flags")

    f14 = verify_extracted_quote(
        {
            "quoted_total_inr": 232000,
            "system_size_value": 2.0,
            "system_size_unit": "kW",
            "is_dcr_mentioned": True,
            "is_almm_mentioned": True,
            "earthing_and_spd_included": True,
        },
        r1,
        True,
        False,
    )
    add(
        14,
        "OCR capacity mismatch detection",
        len(f14) == 2
        and any("Fair" in fl for fl in f14)
        and any("Capacity Mismatch" in fl for fl in f14),
        "Fair price + Capacity Mismatch raised",
    )

    f15 = verify_extracted_quote(
        {
            "quoted_total_inr": 232000,
            "system_size_value": 4.0,
            "system_size_unit": "kW",
            "is_dcr_mentioned": True,
            "is_almm_mentioned": True,
            "earthing_and_spd_included": True,
        },
        r1,
        True,
        False,
    )
    add(15, "OCR compliant & fair quote pass", len(f15) == 1 and "Fair" in f15[0], "Fair price, 0 compliance flags")

    # Cases 16-18: AI guardrail & telemetry unit tests
    orig_letter = "Benchmark ₹2,28,000, Subsidy ₹78,000, Capacity 4.0 kW."
    polished_hi = "मानक लागत ₹२,२८,०००, सब्सिडी ₹78000, क्षमता 4 kW।"
    add(
        16,
        "Digit-lock accepts lakh commas & Devanagari",
        verify_numbers_preserved(orig_letter, polished_hi),
        "₹2,28,000 == ₹२,२८,०००; 4.0 == 4",
    )

    mutated_letter = "Benchmark ₹2,28,000, Subsidy ₹75,000, Capacity 4.0 kW."
    add(
        17,
        "Digit-lock rejects mutated subsidy figure",
        not verify_numbers_preserved(orig_letter, mutated_letter),
        "Blocked ₹78,000 -> ₹75,000 edit",
    )

    mock_resp = SimpleNamespace(
        usage_metadata=SimpleNamespace(
            prompt_token_count=310,
            candidates_token_count=145,
            thoughts_token_count=25,
            total_token_count=480,
        )
    )
    m18 = _extract_usage_metrics(mock_resp, "gemini-3.6-flash", 1.24, "in", "out")
    add(
        18,
        "Real Gemini usage_metadata telemetry parser",
        m18["telemetry_source"] == "gemini_api"
        and m18["in_tok"] == 310
        and m18["out_tok"] == 145
        and m18["thoughts_tok"] == 25
        and m18["tot_tok"] == 480,
        f"src={m18['telemetry_source']}, tot={m18['tot_tok']} tok",
    )

    return rows


# Backwards-compatible alias
run_all_15_accuracy_checks = run_all_accuracy_checks
