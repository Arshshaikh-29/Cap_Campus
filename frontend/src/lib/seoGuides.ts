export interface SEOGuideTable {
  caption: string;
  headers: string[];
  rows: string[][];
  sourceNote: string;
}

export interface SEOGuideSection {
  heading: string;
  paragraphs: string[];
  bullets?: string[];
  table?: SEOGuideTable;
}

export interface SEOGuideFAQ {
  question: string;
  answer: string;
}

export interface SEOGuideArticle {
  slug: string;
  shortTitle: string;
  title: string;
  metaDescription: string;
  keywords: string[];
  categoryBadge: string;
  updatedLabel: string;
  heroSummary: string;
  ctaLabel: string;
  ctaHref: string;
  sections: SEOGuideSection[];
  faqs: SEOGuideFAQ[];
}

export const SITE_BASE_URL =
  process.env.NEXT_PUBLIC_SITE_URL || "https://cap-campus.vercel.app";

export const SEO_GUIDES: SEOGuideArticle[] = [
  {
    slug: "mht-cet-college-predictor",
    shortTitle: "MHT-CET College Predictor Guide",
    title: "MHT-CET College Predictor (2026–27): Official CAP Cutoffs, Rank Scale & Band Strategy",
    metaDescription:
      "Predict Maharashtra engineering colleges from your MHT-CET percentile or State Merit Rank using 198,336 official State CET Cell CAP Round 1–4 cutoffs (2023–2026), category quotas, and FRA fees.",
    keywords: [
      "MHT CET college predictor",
      "MHT CET percentile to college",
      "Maharashtra CAP college predictor",
      "DTE Maharashtra engineering cutoffs",
      "MHT CET rank vs percentile",
    ],
    categoryBadge: "Predictor Methodology",
    updatedLabel: "Verified on 2023–2026 State CET Cell Archives",
    heroSummary:
      "Understand how MHT-CET percentiles translate to State Merit Ranks across 400 DTE Maharashtra engineering institutes, and how to balance Safe, Moderate, and Ambitious options in your CAP Option Form.",
    ctaLabel: "Launch MHT-CET College Predictor",
    ctaHref: "/?start=1",
    sections: [
      {
        heading: "Why Percentile Alone Can Mislead MHT-CET Candidates",
        paragraphs: [
          "As total MHT-CET PCM test-takers expand each admission cycle, identical percentiles correspond to different State Merit Ranks year over year. Evaluating a 97.50 percentile purely by flat percentile subtraction can distort reachability at the top end (99.0–99.99%ile), where a 0.20%ile gap spans hundreds of merit ranks.",
          "CAP Compass normalizes 198,336 official State CET Cell cutoff records (2023–2026, Rounds 1–4) onto the latest empirical State Merit Rank curve and evaluates every course by both Rank Ratio and multi-year cutoff stability.",
        ],
        bullets: [
          "Safe (Historically Within Range): Student rank is at or better than the latest closing cutoff (Rank Ratio ≤ 1.00 or +0.00%ile+ positive margin).",
          "Moderate (Target Possibility): Close competitive band (Rank Ratio ≤ 1.22) — prime targets for CAP Round 2, Round 3, and Round 4 betterment.",
          "Ambitious (Dream Stretch): Upward reach (Rank Ratio ≤ 1.55) — place at the top of your CAP preference list so you never cap your betterment ceiling.",
        ],
      },
      {
        heading: "Verified 2026 Maharashtra Tier-1 Computer / CSE Cutoff Benchmarks",
        paragraphs: [
          "Below are verified 2026 State CET Cell Stage-I closing percentiles and State Merit Ranks for flagship autonomous engineering institutes in Maharashtra:",
        ],
        table: {
          caption: "Premier Autonomous Institutes — 2026 CAP Round 1 Computer / CSE Benchmarks",
          headers: ["DTE Code", "Institute", "City", "Category", "2026 R1 Cutoff", "Annual Open Fee", "NIRF Median"],
          rows: [
            ["3012", "VJTI Mumbai (Computer Engg)", "Mumbai", "GOPENS", "99.99% (#71)", "₹85,500", "₹10.90 LPA"],
            ["6006", "COEP Technological University (CSE)", "Pune", "GOPENS", "99.98% (#150)", "₹1,56,464", "₹10.50 LPA"],
            ["3215", "SPIT Andheri (Computer Engg)", "Mumbai", "GOPENS", "99.83% (#734)", "₹2,10,000", "₹13.00 LPA"],
            ["6271", "PICT Dhankawadi (Computer Engg)", "Pune", "GOPENS", "99.79% (#929)", "₹1,23,000", "₹8.38 LPA"],
            ["3199", "DJ Sanghvi Vile Parle (Computer Engg)", "Mumbai", "GOPENS", "99.61% (#1,698)", "₹2,25,000", "₹7.80 LPA"],
            ["6007", "Walchand College of Engineering (CSE)", "Sangli", "GOPENS", "99.49% (#2,196)", "₹90,000", "₹9.24 LPA"],
            ["6276", "MKSSS Cummins Women's (Computer Engg)", "Pune", "LOPENS", "99.40% (#2,566)", "₹1,72,000", "₹11.00 LPA"],
            ["6273", "VIT Bibwewadi (Computer Engg)", "Pune", "GOPENS", "99.09% (#3,967)", "₹2,06,000", "₹7.80 LPA"],
            ["6175", "PCCOE Nigdi (Computer Engg)", "Pune", "GOPENS", "98.55% (#6,263)", "₹1,68,000", "₹4.80 LPA"],
          ],
          sourceNote: "Sources: Official State CET Cell 2026 CAP Round-I Stage-I Allotment Cutoffs, Maharashtra FRA & Govt. Fee Circulars, and MoE NIRF 2025 Submitted Filings.",
        },
      },
    ],
    faqs: [
      {
        question: "Does a historical MHT-CET cutoff guarantee seat allotment?",
        answer:
          "No. Historical cutoffs reflect the last merit rank admitted in prior State CET Cell rounds and vary with applicant volume, seat intake changes, and branch demand. Always include at least 5–8 Safe backup options in your CAP Option Form.",
      },
      {
        question: "Should I predict using my MHT-CET percentile or State Merit Rank?",
        answer:
          "Before the provisional merit list is published by State CET Cell, use your MHT-CET percentile. Once your official State Merit Rank is released, use your exact merit rank for maximum precision.",
      },
    ],
  },
  {
    slug: "mht-cet-college-predictor-2027",
    shortTitle: "MHT-CET 2027 Predictor & Targets",
    title: "MHT-CET College Predictor 2027: Target PCM Marks, Percentile Bands & Preparation Roadmap",
    metaDescription:
      "Planning for MHT-CET 2027? See calibrated PCM marks-out-of-200 to percentile targets, 2026–27 sanctioned engineering seat totals (194,235 seats), and target cutoffs for COEP, VJTI, SPIT & PICT.",
    keywords: [
      "MHT CET college predictor 2027",
      "MHT CET 2027 marks vs percentile",
      "COEP VJTI target marks MHT CET 2027",
      "MHT CET 2027 engineering admission",
    ],
    categoryBadge: "2027 Aspirant Roadmap",
    updatedLabel: "Calibrated on 2023–2026 Multi-Year CET Cell Curves",
    heroSummary:
      "For Class 12 engineering aspirants targeting MHT-CET 2027: benchmark the PCM marks (out of 200) and percentile bands historically required for Maharashtra's top autonomous and government engineering colleges.",
    ctaLabel: "Test What-If Score Targets",
    ctaHref: "/?start=1",
    sections: [
      {
        heading: "Calibrated MHT-CET PCM Marks (Out of 200) to Percentile Benchmarks",
        paragraphs: [
          "State CET Cell normalizes raw PCM marks (Mathematics: 100 marks, Physics: 50 marks, Chemistry: 50 marks; no negative marking) across multiple exam shifts into NTA-style session percentiles.",
          "While exact shift difficulty shifts raw marks by ±5–8 marks, four years of State CET Cell normalization data establish reliable target bands for 2027 aspirants:",
        ],
        table: {
          caption: "Empirical MHT-CET PCM Marks vs. Percentile & Typical Campus Tier",
          headers: ["PCM Marks (/200)", "Typical Percentile Band", "Approx. State Merit Rank", "Representative CS/IT/ECE Reach (Open)"],
          rows: [
            ["165 – 180+", "99.75 – 99.99%ile", "#1 – #1,100", "VJTI Mumbai, COEP Pune, SPIT Mumbai, PICT Pune CS/IT"],
            ["145 – 164", "99.00 – 99.70%ile", "#1,200 – #4,200", "Walchand Sangli, DJ Sanghvi, Cummins Pune, VIT Pune CS"],
            ["125 – 144", "97.40 – 98.95%ile", "#4,500 – #11,500", "PCCOE Pune, GCOE Nagpur/Aurangabad, KJSIT, Vesit, Thadomal"],
            ["105 – 124", "94.50 – 97.30%ile", "#12,000 – #22,000", "I2IT Pune, AISSMS, MIT Alandi, SIES, Thakur, Vidyalankar, Fr. Agnel"],
            ["85 – 104", "88.50 – 94.40%ile", "#22,500 – #46,000", "Mid-tier SPPU / Mumbai Univ / Nagpur autonomous & regional campuses"],
          ],
          sourceNote: "Note: Shift-wise normalization varies each session; treat PCM mark ranges as preparation benchmarks rather than fixed official cutoffs.",
        },
      },
      {
        heading: "Statewide Seat Supply Going Into 2027",
        paragraphs: [
          "Across the official A.Y. 2026–27 State CET Cell Seat Matrix, Maharashtra offers 194,235 sanctioned first-year B.E./B.Tech intake seats across 2,339 choice codes and 387+ participating institutes, supplemented by 5% supernumerary TFWS zero-tuition seats for families with annual income below ₹8 Lakh.",
          "Aspirants appearing for both JEE Main 2027 and MHT-CET 2027 also compete automatically for the 15% All-India (JEE Main) quota inside private unaided and autonomous Maharashtra CAP colleges.",
        ],
      },
    ],
    faqs: [
      {
        question: "Should MHT-CET 2027 aspirants also appear for JEE Main 2027?",
        answer:
          "Yes. Apart from opening 32 NITs, 26 IIITs, and VNIT Nagpur through JoSAA, your JEE Main percentile gives you a second merit pathway into Maharashtra CAP private/autonomous colleges via the 15% All-India CAP quota.",
      },
      {
        question: "Which certificates should reserved and EBC/TFWS candidates prepare early for 2027?",
        answer:
          "Ensure Maharashtra Domicile, Income Certificate (< ₹8 Lakh valid up to March 31 of the admission year), Caste Validity Certificate, and Non-Creamy Layer (NCL, for OBC/SEBC/VJNT) are applied for well before May 2027.",
      },
    ],
  },
  {
    slug: "mht-cet-colleges-at-95-percentile",
    shortTitle: "MHT-CET Colleges at 95 Percentile",
    title: "Best MHT-CET Engineering Colleges at 95 Percentile (Pune, Mumbai & Maharashtra Cutoffs)",
    metaDescription:
      "Scored around 94–96 percentile in MHT-CET? Explore verified 2026 CAP closing cutoffs for Computer, IT, AI & DS, and ENTC colleges in Pune, Mumbai, Navi Mumbai, and Nagpur.",
    keywords: [
      "MHT CET colleges at 95 percentile",
      "95 percentile in MHT CET colleges Pune",
      "95 percentile MHT CET Mumbai colleges",
      "CS IT colleges at 95 percentile MHT CET",
    ],
    categoryBadge: "Score Band Guide (94–96%ile)",
    updatedLabel: "Verified 2026 State CET Cell CAP Cutoffs",
    heroSummary:
      "A 95.00 percentile in MHT-CET places you around State Merit Rank #18,500–#21,000 — a highly strategic band where smart Home University (70% H), Ladies (30% L), Minority, and Round 2–4 betterment choices unlock strong CS, IT, AI & DS, and ENTC programs.",
    ctaLabel: "Check Exact 95%ile Matches for Your Category",
    ctaHref: "/?p_prefill=95.0&start=1",
    sections: [
      {
        heading: "Verified 2026 CAP Cutoffs Near 95–96.4 Percentile (Pune, Mumbai & Nagpur)",
        paragraphs: [
          "The table below lists actual 2026 State CET Cell General Open (GOPENS / GOPENH / GOPENO) closing percentiles in the 95.1%–96.4% window across Pune, Mumbai, Navi Mumbai, and Nagpur. Reserved categories (OBC, SEBC, EWS, SC, ST, VJNT) and Home-University / Ladies pools often unlock even higher-ranked campuses at 95 percentile:",
        ],
        table: {
          caption: "Verified 2026 CAP Closing Cutoffs in the 95.10% – 96.40%ile Window",
          headers: ["DTE Code", "College Name", "City", "Branch", "Quota & Round", "2026 Cutoff"],
          rows: [
            ["6754", "International Institute of Information Technology (I2IT)", "Pune", "Computer Engineering", "GOPENS • R4", "96.40% (#15,371)"],
            ["6282", "AISSMS Institute of Information Technology (IOIT)", "Pune", "AI & Data Science", "GOPENS • R4", "96.36% (#15,520)"],
            ["3211", "SIES Graduate School of Technology", "Navi Mumbai", "Computer Engineering", "GOPENS • R3", "96.16% (#16,421)"],
            ["3139", "Vidyalankar Institute of Technology", "Mumbai", "Electronics & Computer", "GOPENS • R2", "96.08% (#16,780)"],
            ["3176", "Thakur College of Engineering & Technology", "Mumbai", "AI & Data Science", "GOPENS • R2", "96.02% (#17,028)"],
            ["3197", "Fr. C. Rodrigues Institute of Technology, Vashi", "Navi Mumbai", "Electronics & Telecom", "GOPENS • R4", "96.02% (#17,011)"],
            ["6141", "JSPM Rajarshi Shahu College of Engg, Tathawade", "Pune", "Electronics & Telecom", "GOPENS • R2", "95.94% (#17,349)"],
            ["6146", "MIT Academy of Engineering, Alandi", "Pune", "Computer Engineering", "GOPENS • R4", "95.51% (#19,017)"],
            ["6754", "International Institute of Information Technology (I2IT)", "Pune", "Electronics & Telecom", "GOPENS • R4", "95.49% (#19,176)"],
            ["3211", "SIES Graduate School of Technology", "Navi Mumbai", "Information Technology", "GOPENS • R3", "95.39% (#19,680)"],
            ["6139", "PES Modern College of Engineering, Shivajinagar", "Pune", "Computer Engineering", "GOPENS • R4", "95.13% (#20,722)"],
            ["6156", "MMCOE Karvenagar", "Pune", "Information Technology", "GOPENS • R2", "95.10% (#20,851)"],
          ],
          sourceNote: "Source: Official State CET Cell 2026 CAP Stage-I Allotment Cutoffs.",
        },
      },
      {
        heading: "Three Tactical Multipliers at 95 Percentile",
        paragraphs: [
          "Students at 94–96 percentile frequently leave higher-tier seats on the table by checking only Round 1 GOPENS cutoffs. Apply these three official CAP rules:",
        ],
        bullets: [
          "Leverage Your 70% Home University Pool (Suffix H): Non-autonomous colleges reserve 70% of CAP seats for students from their Home University region (SPPU, Mumbai Univ, RTMNU, etc.), often closing 0.5%–1.8%ile lower than Other-University (O) seats.",
          "Include Sibling Tech Branches: Adding Information Technology, AI & Data Science, and Electronics & Computer Engineering alongside Computer Engineering expands your realistic Tier-2 campus reach by 3×.",
          "Hold Seat via 'Not Freeze (Betterment)' Through Round 3/4: Many Pune and Mumbai campuses relax by 0.40%–1.10%ile between Round 1 and Round 4.",
        ],
      },
    ],
    faqs: [
      {
        question: "Can I get CS or IT in Pune at 95 percentile in MHT-CET?",
        answer:
          "Yes. In 2026 CAP rounds, autonomous and SPPU campuses such as MIT Academy of Engineering Alandi (95.51%), PES Modern Shivajinagar (95.13%), and MMCOE Karvenagar IT (95.10%) closed right around 95.1–95.5%ile for GOPENS, with additional options opening for OBC, SEBC, EWS, and Ladies quotas.",
      },
      {
        question: "Should I take ENTC at a higher-tier college or CS at a mid-tier college at 95 percentile?",
        answer:
          "Compare both 4-year net fees and verified NIRF median packages. At autonomous institutes with strong software placement eligibility for ENTC/ECE, ENTC often delivers higher median CTC, whereas students focused strictly on core software coursework may prefer CS/IT/AI&DS.",
      },
    ],
  },
  {
    slug: "maharashtra-engineering-college-cutoffs",
    shortTitle: "Maharashtra Engineering Cutoffs",
    title: "Maharashtra Engineering College Cutoffs (2023–2026): Category Codes, Quotas & Fee Waivers",
    metaDescription:
      "Complete decoder for Maharashtra State CET Cell engineering cutoffs: GOPENS, GOPENH, GOPENO, LOPENS, OBC, SEBC, EWS, TFWS, Minority 51%, and MahaDBT tuition fee waivers.",
    keywords: [
      "Maharashtra engineering college cutoffs",
      "DTE Maharashtra cutoff list",
      "GOPENS GOPENH GOPENO meaning",
      "TFWS cutoff Maharashtra engineering",
      "MHT CET category wise cutoffs",
    ],
    categoryBadge: "Official Quota Decoder",
    updatedLabel: "Covers 400 DTE Institutes & 198,336 Records",
    heroSummary:
      "Official State CET Cell cutoff PDFs contain dozens of seat-category codes and 9/10-digit choice code suffixes. Master how every quota pool works before locking your CAP Option Form.",
    ctaLabel: "Explore All 400 College Cutoffs",
    ctaHref: "/?start=1",
    sections: [
      {
        heading: "Decoding State CET Cell Category & Quota Codes",
        paragraphs: [
          "Every Maharashtra CAP cutoff code combines three attributes: Horizontal Gender/Special Prefix (G = General, L = Ladies 30%, PWD, DEF), Reservation Category (OPEN, OBC, SEBC, SC, ST, VJ, NT1/2/3), and Seat-Allocation Level (S = State Level, H = 70% Home University, O = 30% Other-Than-Home University).",
        ],
        table: {
          caption: "Official Maharashtra CAP Category & Special Quota Reference",
          headers: ["Category Code", "Full Official Meaning", "Who Can Compete", "MahaDBT / Fee Benefit (< ₹8L Income)"],
          rows: [
            ["GOPENS / LOPENS", "General / Ladies Open — State Level", "All Maharashtra domicile candidates at autonomous/govt colleges", "EBC 50% Tuition Waiver (100% for Girls)"],
            ["GOPENH / GOPENO", "Home Univ (70%) / Other Univ (30%)", "Non-autonomous colleges split by candidate's qualifying university", "EBC 50% Tuition Waiver (100% for Girls)"],
            ["GOBCS / LOBCS", "OBC (General / Ladies 30%)", "Valid Maharashtra OBC + Non-Creamy Layer (NCL)", "50% Tuition Waiver (100% for Girls)"],
            ["GSEBCS / LSEBCS", "SEBC Quota (General / Ladies)", "Valid Maharashtra SEBC + Non-Creamy Layer (NCL)", "50% Tuition Waiver (100% for Girls)"],
            ["EWS", "Economically Weaker Section (10%)", "Unreserved category with valid Maharashtra EWS (< ₹8L)", "50% Tuition Waiver (100% for Girls)"],
            ["TFWS", "Tuition Fee Waiver Scheme (5% Supernumerary)", "Any Maharashtra candidate with annual family income < ₹8L", "100% Tuition Fee Waived upfront"],
            ["GSCS / GSTS", "Scheduled Caste / Scheduled Tribe", "Valid Maharashtra SC / ST Caste & Validity Certificate", "100% Tuition + Exam Fee Scholarship"],
            ["MI", "Linguistic / Religious Minority (51%)", "Eligible Maharashtra minority candidates at minority institutes", "Girls 100% / Minority Scholarship rules"],
          ],
          sourceNote: "Sources: State CET Cell Information Brochure A.Y. 2026–27 & Maharashtra Higher and Technical Education GRs.",
        },
      },
      {
        heading: "Choice Code Trailing Letters Explained (T, F, L, K, U)",
        paragraphs: [
          "When filling your Option Form on cetcell.mahacet.org, pay close attention to trailing letters on 9- or 10-digit DTE choice codes:",
        ],
        bullets: [
          "Ending in 'T' (TFWS): Dedicated 5% supernumerary zero-tuition seat. Place the '...T' code immediately above the regular choice code of the same branch if your family income is under ₹8 Lakh.",
          "Ending in 'F' (Female): Women-only institute or dedicated female division.",
          "Ending in 'L' (Language): Regional-language (Marathi) medium engineering division.",
          "Ending in 'K' or 'U' / 'E': Konkan region quota ('K') or Un-Aided / Second-shift division ('U' / 'E').",
        ],
      },
    ],
    faqs: [
      {
        question: "Do Linguistic or Religious Minority colleges (like DJ Sanghvi, Thadomal, SIES, Fr. Agnel) have OBC/SC/ST CAP quotas?",
        answer:
          "Under statutory minority institution rules in Maharashtra CAP, minority colleges allocate 51% seats to MI (Minority) and remaining CAP seats through State-Level Open (GOPENS / LOPENS) plus TFWS where applicable — they do not have separate caste-wise SC/ST/OBC reservation pools.",
      },
      {
        question: "Are MahaDBT tuition fee waivers available in ACAP Spot Rounds or 20% ILS seats?",
        answer:
          "No. MahaDBT category, EBC, and Maharashtra Girls 100% Tuition Waivers require centralized CAP Round allotment. Admissions taken through post-CAP ACAP Spot rounds or 20% Institutional Quota (ILS) pay standard Open/Institute fees.",
      },
    ],
  },
  {
    slug: "cap-round-1-cutoffs",
    shortTitle: "CAP Round 1 Cutoffs & Auto-Freeze",
    title: "MHT-CET CAP Round 1 Cutoffs (2026): Top College Closing Ranks & Auto-Freeze Rule",
    metaDescription:
      "Review official MHT-CET CAP Round 1 closing percentiles and ranks across Maharashtra's top engineering colleges, and avoid the fatal Preference #1 Auto-Freeze mistake.",
    keywords: [
      "CAP Round 1 cutoffs",
      "MHT CET CAP Round 1 cutoff 2026",
      "CAP Round 1 auto freeze rule",
      "COEP VJTI PICT SPIT Round 1 cutoff",
    ],
    categoryBadge: "CAP Round 1 Strategy",
    updatedLabel: "36,005 Verified 2026 CAP Round 1 Records",
    heroSummary:
      "CAP Round 1 establishes the opening benchmark for the entire admission season — and enforces the strict Preference #1 Auto-Freeze rule that permanently locks candidates who place a backup college at #1.",
    ctaLabel: "Filter Predictions by CAP Round 1",
    ctaHref: "/?start=1",
    sections: [
      {
        heading: "The Golden Rule of CAP Round 1: Never Put a Backup at Preference #1",
        paragraphs: [
          "State CET Cell processes your Option Form strictly from Preference #1 downward. If you are allotted Preference #1 in CAP Round 1, your seat is automatically frozen (Auto-Freeze) — paying the ₹1,000 Seat Acceptance Fee confirms admission permanently, and you are barred from participating in CAP Rounds 2, 3, and 4.",
          "Conversely, if you are allotted Preference #2 or lower, you can select 'Not Freeze (Betterment)', locking your Round 1 seat as a 100% protected safety net while competing for higher preferences in Round 2.",
        ],
      },
      {
        heading: "2026 CAP Round 1 Official Closing Cutoffs (Top Autonomous Campuses)",
        paragraphs: [
          "Across 36,005 verified 2026 CAP Round 1 cutoff rows in CAP Compass, flagship Computer and IT programs closed at the following Stage-I General & Ladies Open marks:",
        ],
        table: {
          caption: "2026 CAP Round 1 Verified Closing Cutoffs — Flagship Maharashtra Campuses",
          headers: ["Institute (DTE Code)", "Program", "GOPENS R1 Cutoff", "LOPENS (Ladies) R1 Cutoff"],
          rows: [
            ["VJTI Mumbai (3012)", "Computer Engineering", "99.99% (#71)", "99.97% (#166)"],
            ["COEP Tech University Pune (6006)", "Computer Science & Engg", "99.98% (#150)", "99.97% (#196)"],
            ["VJTI Mumbai (3012)", "Information Technology", "99.96% (#243)", "99.89% (#480)"],
            ["SPIT Andheri Mumbai (3215)", "Computer Engineering", "99.83% (#734)", "99.73% (#1,187)"],
            ["PICT Pune (6271)", "Computer Engineering", "99.79% (#929)", "99.73% (#1,150)"],
            ["DJ Sanghvi Mumbai (3199)", "Computer Engineering", "99.61% (#1,698)", "99.50% (#2,148)"],
            ["Walchand Sangli (6007)", "Computer Science & Engg", "99.49% (#2,196)", "98.96% (#4,520)"],
            ["VIT Bibwewadi Pune (6273)", "Computer Engineering", "99.09% (#3,967)", "98.66% (#5,785)"],
            ["PCCOE Nigdi Pune (6175)", "Computer Engineering", "98.55% (#6,263)", "98.52% (#6,419)"],
          ],
          sourceNote: "Source: Official State CET Cell 2026 CAP Round-I Cutoff Archive.",
        },
      },
    ],
    faqs: [
      {
        question: "What happens if I don't pay the Seat Acceptance Fee after a Round 1 allotment?",
        answer:
          "If you do not accept the seat and complete online self-verification + Seat Acceptance Fee payment within the Round 1 window, you forfeit the Round 1 allotted seat, though you can submit a fresh Option Form in Round 2.",
      },
      {
        question: "How many choices can I fill in CAP Round 1?",
        answer:
          "State CET Cell allows up to 300 choice codes. A disciplined 35–60 choice list ordered strictly by genuine campus/branch quality (Dream → Target → Safe) prevents non-allotment without clutter.",
      },
    ],
  },
  {
    slug: "cap-round-2-cutoffs",
    shortTitle: "CAP Round 2 Cutoffs & Float Drops",
    title: "MHT-CET CAP Round 2 Cutoffs: Betterment (Float) Relaxation & Option Form Edits",
    metaDescription:
      "Learn how MHT-CET CAP Round 2 cutoffs move as JoSAA/IIT/NIT dual-applicants vacate seats, and how to edit your Round 2 Option Form safely without losing your Round 1 backup.",
    keywords: [
      "CAP Round 2 cutoffs",
      "MHT CET CAP Round 2 cutoff drops",
      "freeze vs betterment CAP Round 2",
      "how to edit option form in CAP Round 2",
    ],
    categoryBadge: "CAP Round 2 Betterment",
    updatedLabel: "34,390 Verified 2026 CAP Round 2 Records",
    heroSummary:
      "CAP Round 2 is the primary betterment round: top dual-board students finalize JoSAA IIT/NIT/BITS seats, triggering cascading upward movement across Maharashtra Tier-1 and Tier-2 engineering colleges.",
    ctaLabel: "Simulate Round 1 → Round 2 Upgrades",
    ctaHref: "/?start=1",
    sections: [
      {
        heading: "How 'Not Freeze (Betterment)' Protects Your Round 1 Seat in Round 2",
        paragraphs: [
          "When you hold a Round 1 seat under 'Not Freeze (Betterment)' and submit an updated Round 2 Option Form, the State CET Cell software automatically appends your Round 1 allotted seat as a virtual safety floor at the bottom of your new Round 2 preferences.",
          "If ANY of the new preferences you listed in Round 2 is allotted to you, your old Round 1 seat is automatically released to another candidate. If NONE of your Round 2 choices clears your rank, you retain your Round 1 seat untouched.",
        ],
        bullets: [
          "Critical Warning: In Round 2, include ONLY courses that you genuinely prefer over your Round 1 seat. If you accidentally place a worse college in your Round 2 list and get allotted to it, your Round 1 seat is gone permanently!",
          "Empirical Round 1 → Round 2 Movement: Ultra-top autonomous CS programs (99.8%+) typically shift by 20–120 merit ranks in Round 2, whereas 94%–98.5%ile Pune and Mumbai courses frequently relax by 400–1,800+ merit ranks.",
        ],
      },
      {
        heading: "Verified 2026 CAP Round 1 → Round 2 Cutoff Progression Examples",
        paragraphs: [
          "Real 2026 State CET Cell Stage-I progression across representative Computer Engineering programs:",
        ],
        table: {
          caption: "2026 CAP Round 1 vs. Round 2 Verified Closing Ranks",
          headers: ["Institute (DTE Code)", "Branch & Quota", "Round 1 Closing", "Round 2 Closing", "Rank Relaxation"],
          rows: [
            ["COEP Tech University (6006)", "CSE • GOPENS", "99.98% (#150)", "99.97% (#170)", "+20 ranks"],
            ["SPIT Andheri Mumbai (3215)", "Computer Engg • GOPENS", "99.83% (#734)", "99.82% (#816)", "+82 ranks"],
            ["PICT Pune (6271)", "Computer Engg • GOPENS", "99.79% (#929)", "99.77% (#1,012)", "+83 ranks"],
            ["DJ Sanghvi Mumbai (3199)", "Computer Engg • LOPENS", "99.50% (#2,148)", "99.44% (#2,408)", "+260 ranks"],
            ["VIT Bibwewadi Pune (6273)", "Computer Engg • LOPENS", "98.66% (#5,785)", "98.62% (#5,991)", "+206 ranks"],
            ["PCCOE Nigdi Pune (6175)", "Computer Engg • GOPENS", "98.55% (#6,263)", "98.44% (#6,781)", "+518 ranks"],
            ["GCOE Nagpur (4025)", "CSE • GOPENH", "97.00% (#12,741)", "96.85% (#13,450)", "+709 ranks"],
          ],
          sourceNote: "Source: Official State CET Cell 2026 CAP Round-I and Round-II Cutoff Archives.",
        },
      },
    ],
    faqs: [
      {
        question: "Do I have to pay the ₹1,000 Seat Acceptance Fee again if I get upgraded in CAP Round 2?",
        answer:
          "No. The ₹1,000 Seat Acceptance Fee paid online during Round 1 carries forward automatically across subsequent CAP rounds.",
      },
      {
        question: "Can I add new choice codes in CAP Round 2 that were not in my Round 1 form?",
        answer:
          "Yes. Every CAP round opens a fresh Option Form window where you can reorder, delete, or add choice codes — just ensure every choice listed in Round 2 is strictly better than the seat you currently hold.",
      },
    ],
  },
  {
    slug: "cap-round-3-cutoffs",
    shortTitle: "CAP Round 3 & Round 4 Cutoffs",
    title: "MHT-CET CAP Round 3 & Round 4 Cutoffs: Final CAP Allotment & ACAP Spot Transition",
    metaDescription:
      "Understand final-round MHT-CET CAP Round 3 and Round 4 cutoff dynamics, vacant-seat Stage-VII conversions, and the 42,842 post-CAP ACAP Spot Round vacancies.",
    keywords: [
      "CAP Round 3 cutoffs",
      "CAP Round 4 cutoffs MHT CET",
      "ACAP spot round vacancies 2026",
      "Stage VII cutoff MHT CET meaning",
    ],
    categoryBadge: "Final CAP & Spot Transition",
    updatedLabel: "34,601 Verified 2026 R3–R4 Records + 42,842 ACAP Seats",
    heroSummary:
      "In the final centralized CAP rounds (Round 3 and Round 4 in recent CET Cell schedules), unfilled reserved quotas convert under Stage-VII rules, followed immediately by institute-level ACAP Spot rounds.",
    ctaLabel: "Check Final-Round & Spot Opportunities",
    ctaHref: "/?start=1",
    sections: [
      {
        heading: "Why Final CAP Round Cutoffs Can Either Drop Sharply or Tighten",
        paragraphs: [
          "Unlike Round 2 (where hundreds of seats are still fluid), Round 3 and Round 4 behave asymmetrically depending on seat vacancies:",
        ],
        bullets: [
          "Continued Relaxation Where Vacancies Remain: For example, PCCOE Pune Computer Engineering (GOPENS) moved from #6,263 (R1) → #6,781 (R2) → #7,039 (R3, 98.38%ile), and Cummins Pune Computer Engineering (LOPENS) moved from #2,566 (R1) → #2,810 (R4, 99.35%ile).",
          "Apparent Tightening When Only 1 Seat Opens: If a branch had zero General Open vacancies in Round 3 except a single high-scorer sliding down from an IIT/NIT withdrawal (e.g., GCOE Nagpur GOPENH printing 98.30% in R3 vs 96.85% in R2), the single-seat closing cutoff looks higher! That is why CAP Compass tracks primary Stage-I cutoffs across all rounds rather than relying blindly on one round.",
          "Stage-VII Inter-Se-Merit Conversion: Unclaimed reserved seats in the final CAP round convert into the common merit pool (recorded as Stage VII), occasionally creating one-off outlier allotments that should never be treated as reproducible safe cutoffs.",
        ],
      },
      {
        heading: "Transitioning From Final CAP Round to 42,842 ACAP Spot Seats",
        paragraphs: [
          "After the final centralized CAP round concludes, State CET Cell publishes the official Vacancy for ACAP (Against CAP) matrix — totaling 42,842 vacant seats across Maharashtra in A.Y. 2026–27 — filled transparently by individual institutes strictly on inter-se MHT-CET / JEE merit.",
          "Crucial financial rule: While centralized CAP allotments preserve full MahaDBT scholarship eligibility (EBC 50%, OBC/SEBC/EWS 50%, Girls 100%, SC/ST 100%), ACAP Spot and 20% ILS admissions require paying standard full Open fees for all 4 years. Always calculate whether the median placement jump pays back the forfeited tuition waiver within 18–24 months.",
        ],
      },
    ],
    faqs: [
      {
        question: "Can I hold my CAP Round 3/4 admitted seat and still attend an ACAP Spot Round at a better college?",
        answer:
          "Students who confirm admission at an allotted CAP college often attend ACAP Spot rounds at top autonomous institutes (such as COEP, VJTI, SPIT, PICT, VIT, Cummins, DJ Sanghvi) within the CET Cell cut-off cancellation deadline; check the current year's Information Brochure fee-refund and original-document retention timelines carefully before cancelling a CAP scholarship seat.",
      },
      {
        question: "What does Stage 'I' vs Stage 'VII' mean in CAP Round 3/4 cutoff PDFs?",
        answer:
          "Stage I represents normal category-pool merit allotment. Stage VII indicates a vacant reserved-category seat converted to General/combined merit in the final round when no eligible candidate remained in that specific sub-quota.",
      },
    ],
  },
  {
    slug: "engineering-college-comparison",
    shortTitle: "Engineering College Comparison",
    title: "Engineering College Comparison (2026): COEP vs VJTI vs SPIT vs PICT vs Walchand",
    metaDescription:
      "Compare Maharashtra's top engineering colleges side-by-side on verified 2026 CAP CS cutoffs, Maharashtra FRA annual fees, Girls/OBC/EBC net payable fees, 2026 intake, and MoE NIRF 2025 median packages.",
    keywords: [
      "engineering college comparison Maharashtra",
      "COEP vs VJTI",
      "SPIT vs PICT comparison",
      "COEP vs VJTI vs SPIT vs PICT placements fees",
      "best ROI engineering colleges Maharashtra",
    ],
    categoryBadge: "Head-to-Head Comparison",
    updatedLabel: "Verified NIRF 2025, FRA Fees & 2026 CAP Data",
    heroSummary:
      "Choosing between Mumbai and Pune's premier engineering campuses requires looking beyond brand reputation to compare 4-year net fees, hostel outlay, verified NIRF median salaries, and branch flexibility.",
    ctaLabel: "Compare Any 4 Colleges Side-by-Side",
    ctaHref: "/?start=1",
    sections: [
      {
        heading: "Head-to-Head Matrix: Top 6 Maharashtra Autonomous Engineering Campuses",
        paragraphs: [
          "Every figure below is sourced directly from official 2026 State CET Cell CAP Round-I Stage-I cutoffs, approved FRA/Institute fee schedules, and MoE NIRF 2025 placement submissions:",
        ],
        table: {
          caption: "COEP vs. VJTI vs. SPIT vs. PICT vs. Walchand vs. Cummins — Verified 2026 Matrix",
          headers: ["Institute (Code)", "City & Status", "2026 CS R1 Cutoff", "Open Annual Fee", "NIRF Median CTC", "Highest CTC", "4-Yr Fee Payback"],
          rows: [
            ["VJTI Mumbai (3012)", "Mumbai • Govt-Aided Autonomous", "99.99% (#71)", "₹85,500/yr", "₹10.90 LPA", "₹57.0 LPA", "~0.31 yrs (< 4 mo)"],
            ["COEP Tech Univ (6006)", "Pune • State Tech University", "99.98% (#150)", "₹1,56,464/yr", "₹10.50 LPA", "₹52.0 LPA", "~0.60 yrs (~7 mo)"],
            ["SPIT Andheri (3215)", "Mumbai • Un-Aided Autonomous", "99.83% (#734)", "₹2,10,000/yr", "₹13.00 LPA", "₹61.5 LPA", "~0.65 yrs (~8 mo)"],
            ["PICT Pune (6271)", "Pune • Un-Aided Autonomous", "99.79% (#929)", "₹1,23,000/yr", "₹8.38 LPA", "₹35.5 LPA", "~0.59 yrs (~7 mo)"],
            ["Walchand Sangli (6007)", "Sangli • Govt-Aided Autonomous", "99.49% (#2,196)", "₹90,000/yr", "₹9.24 LPA", "₹43.0 LPA", "~0.39 yrs (< 5 mo)"],
            ["Cummins Women's (6276)", "Pune • Women's Autonomous", "99.40% (#2,566)", "₹1,72,000/yr", "₹11.00 LPA", "₹50.0 LPA", "~0.63 yrs (~7.5 mo)"],
          ],
          sourceNote: "Sources: State CET Cell 2026 CAP R1 Cutoffs, MoE NIRF 2025 Engineering Submissions & Institute TPO Reports.",
        },
      },
      {
        heading: "Key Decision Trade-Offs Students Should Weigh",
        paragraphs: [
          "Notice how close the 4-year ROI payback is across all six campuses (under 8 months of first-year gross median CTC, and even faster when EBC 50% or Maharashtra Girls 100% Tuition Waiver applies):",
        ],
        bullets: [
          "VJTI vs. COEP: VJTI offers lower statutory fees (₹85.5K/yr) and Mumbai fintech/quant recruiter proximity, while COEP offers a broader multi-disciplinary university campus ecosystem in Pune.",
          "SPIT vs. PICT: SPIT concentrates exclusively on high-demand computing/electronics branches (CS, CSE-AI/DS, CE, EXTC) yielding a ₹13.0 LPA NIRF median, whereas PICT offers significantly lower Pune tuition (₹1.23L/yr) and deep coding-contest culture.",
          "Walchand Sangli & Cummins Pune: For ranks #2,000–#3,800, Walchand CSE (₹90K/yr fee, ₹9.24L median) and Cummins Women's Pune (₹11.0L median, Microsoft/Salesforce/Goldman Sachs recruiters) frequently outperform costlier private alternatives in Mumbai/Pune.",
        ],
      },
    ],
    faqs: [
      {
        question: "How do VNIT Nagpur (JoSAA) and COEP / VJTI (Maharashtra CAP) compare?",
        answer:
          "VNIT Nagpur (MoE NIRF Top-40 NIT) admits via JEE Main through JoSAA with 50% Home State quota for Maharashtra students and offers 66.7%–100% MoE tuition remission for family incomes below ₹5 Lakh, while COEP and VJTI CS/IT command extraordinarily strong software/fintech placements in Pune and Mumbai. Use CAP Compass's Cross-Board Wealth Matrix to compare your exact reachable branches across both.",
      },
      {
        question: "Can I compare up to 4 colleges branch-by-branch for my exact reservation category?",
        answer:
          "Yes. Sign in free on CAP Compass and open the Compare Colleges tool (or ask the AI Counsellor 'Compare VJTI vs SPIT vs PICT for GOBCS') to compare category-specific cutoffs, fees, intake, and placements side-by-side.",
      },
    ],
  },
];

export function getSEOGuideBySlug(slug: string): SEOGuideArticle | undefined {
  return SEO_GUIDES.find((g) => g.slug === slug);
}
