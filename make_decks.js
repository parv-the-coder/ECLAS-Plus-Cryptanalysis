const pptxgen = require("pptxgenjs");
const path = require("path");

// ---------------------------------------------------------------- palette
const INK = "141A2E";      // deep navy, dominant on dark slides
const INK2 = "232B45";     // lifted navy for cards on dark
const PAPER = "FFFFFF";
const MIST = "F2F4F8";     // card fill on light slides
const BODY = "36405C";
const MUTED = "6B7590";
const BROKEN = "B0413E";   // red: a broken property, an attack
const FIXED = "2F7A5A";    // green: a repaired property
const COOL = "2F6F9F";     // blue: neutral / measurement
const AMBER = "C08A2E";    // amber: the paper's own claim

const HEAD = "Cambria";
const SANS = "Calibri";

const RES = path.join(__dirname, "End_Submission", "results");

// ---------------------------------------------------------------- helpers
function deck() {
  const p = new pptxgen();
  p.layout = "LAYOUT_WIDE";           // 13.3 x 7.5
  p.author = "RIS Project Team";
  return p;
}

// dark full-bleed slide
function dark(pres) {
  const s = pres.addSlide();
  s.background = { color: INK };
  return s;
}
function light(pres) {
  const s = pres.addSlide();
  s.background = { color: PAPER };
  return s;
}

// standard content-slide title
function title(s, text, sub) {
  s.addText(text, {
    x: 0.6, y: 0.42, w: 12.1, h: 0.72, isTextBox: true, margin: 0,
    fontFace: HEAD, fontSize: 34, bold: true, color: INK, align: "left",
  });
  if (sub) {
    s.addText(sub, {
      x: 0.6, y: 1.16, w: 12.1, h: 0.38, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 14, color: MUTED, italic: true,
    });
  }
}

// the repeated motif: a labelled badge in a filled circle
function badge(s, x, y, label, color, d) {
  const dia = d || 0.62;
  s.addShape("ellipse", { x, y, w: dia, h: dia, fill: { color } });
  s.addText(label, {
    x, y, w: dia, h: dia, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: label.length > 2 ? 12 : 15, bold: true,
    color: PAPER, align: "center", valign: "middle",
  });
}

function card(s, x, y, w, h, fill) {
  s.addShape("roundRect", {
    x, y, w, h, rectRadius: 0.08,
    fill: { color: fill || MIST },
  });
}

// a card carrying a badge, a heading and a body paragraph
function findingCard(s, x, y, w, h, tag, tagColor, head, body, onDark) {
  card(s, x, y, w, h, onDark ? INK2 : MIST);
  badge(s, x + 0.28, y + 0.28, tag, tagColor, 0.56);
  s.addText(head, {
    x: x + 1.0, y: y + 0.26, w: w - 1.28, h: 0.36, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 15, bold: true, color: onDark ? PAPER : INK,
  });
  s.addText(body, {
    x: x + 1.0, y: y + 0.66, w: w - 1.28, h: h - 0.92, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 11.5, color: onDark ? "C3CADB" : BODY,
    lineSpacingMultiple: 1.12,
  });
}

// monospace block, e.g. an equation or terminal output
function mono(s, x, y, w, h, lines, opts) {
  const o = opts || {};
  s.addShape("roundRect", {
    x, y, w, h, rectRadius: 0.06,
    fill: { color: o.fill || INK },
  });
  s.addText(Array.isArray(lines) ? lines.join("\n") : lines, {
    x: x + 0.26, y: y + 0.18, w: w - 0.52, h: h - 0.36, isTextBox: true,
    margin: 0, fontFace: "Courier New", fontSize: o.size || 13,
    color: o.color || "E8ECF4", lineSpacingMultiple: 1.18, valign: "top",
  });
}

// big number callout
function stat(s, x, y, w, value, label, color) {
  s.addText(value, {
    x, y, w, h: 0.86, isTextBox: true, margin: 0,
    fontFace: HEAD, fontSize: 46, bold: true, color, align: "center",
  });
  s.addText(label, {
    x, y: y + 0.88, w, h: 0.52, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 11.5, color: MUTED, align: "center",
    lineSpacingMultiple: 1.1,
  });
}

function footer(s, text) {
  s.addText(text, {
    x: 0.6, y: 6.92, w: 12.1, h: 0.3, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 9.5, color: MUTED,
  });
}

// simple table helper with our styling
function table(s, x, y, w, rows, colW, opts) {
  const o = opts || {};
  s.addTable(rows, {
    x, y, w, colW,
    border: { type: "solid", color: "DDE2EC", pt: 0.75 },
    fontFace: SANS, fontSize: o.size || 12, color: BODY,
    valign: "middle", rowH: o.rowH || 0.34,
    margin: [0.06, 0.12, 0.06, 0.12],
  });
}

function hdr(t) {
  return { text: t, options: { bold: true, color: PAPER, fill: { color: INK }, fontSize: 11.5 } };
}

// =========================================================== MID DECK
function buildMid() {
  const p = deck();

  // --- 1 title
  let s = dark(p);
  s.addText("Breaking ECLAS", {
    x: 0.9, y: 1.85, w: 11.5, h: 1.0, isTextBox: true, margin: 0,
    fontFace: HEAD, fontSize: 54, bold: true, color: PAPER,
  });
  s.addText("A certificate-less aggregate signature scheme for VANET-enhanced smart grids, and why it does not work",
    { x: 0.9, y: 2.92, w: 10.6, h: 0.8, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 17, color: "AEB8CF", lineSpacingMultiple: 1.15 });
  s.addShape("rect", { x: 0.9, y: 4.0, w: 1.5, h: 0.035, fill: { color: BROKEN } });
  s.addText([
    { text: "Vallent, Hanyurwimfura, Mikeka", options: { bold: true, color: PAPER, breakLine: true } },
    { text: "Sensors 2021, 21(9), 2900   |   Topic 6", options: { color: "8E9AB8" } },
  ], { x: 0.9, y: 4.35, w: 8, h: 0.7, isTextBox: true, margin: 0, fontFace: SANS, fontSize: 13.5 });
  s.addText("Mid-semester submission   |   Research in Information Security   |   Team of 3", {
    x: 0.9, y: 6.35, w: 11, h: 0.35, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 12, color: "6E7A99" });
  s.addNotes("We were assigned this paper. We implemented it, then broke it. Five attacks, all running code. This deck shows the break and the corrected performance analysis.");

  // --- 2 what the paper claims
  s = light(p);
  title(s, "What the paper claims", "Sensors 2021, 21(9), 2900 -- an ECC-based certificate-less aggregate signature scheme");
  const claims = [
    ["Conditional privacy", "Time-limited pseudo-identities. Anonymous to everyone, reversible by the tracing authority alone."],
    ["No key escrow", "The vehicle adds a secret value the KGC never sees, so the KGC cannot sign on its behalf."],
    ["No pairings", "Elliptic curve operations only. No bilinear pairing, no map-to-point hash."],
    ["Best-in-class speed", "0.8841 ms to sign and 0.8841 ms to verify -- faster than the five schemes it compares against."],
  ];
  claims.forEach((c, i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.78 + Math.floor(i / 2) * 1.62;
    findingCard(s, x, y, 5.85, 1.42, String(i + 1), COOL, c[0], c[1]);
  });
  mono(s, 0.6, 5.18, 12.1, 1.06, [
    "Table 2 of the paper marks all six security features as satisfied:",
    "SF-1 authentication   SF-2 anonymity   SF-3 traceability   SF-4 unlinkability   SF-5 no escrow   SF-6 attack resistance",
  ], { size: 12 });
  footer(s, "Every claim above is examined in this deck.");
  s.addNotes("Four headline claims. We tested all of them.");

  // --- 3 the structural obligation
  s = light(p);
  title(s, "Certificate-less cryptography has one obligation", "and it is the one this scheme fails");
  s.addText([
    { text: "PKI", options: { bold: true, fontSize: 16, color: INK, breakLine: true } },
    { text: "Every public key carries a certificate. Costly in bandwidth and management.", options: { fontSize: 12.5, color: BODY } },
  ], { x: 0.7, y: 1.9, w: 3.7, h: 1.0, isTextBox: true, margin: 0, fontFace: SANS });
  s.addText([
    { text: "Identity-based", options: { bold: true, fontSize: 16, color: INK, breakLine: true } },
    { text: "No certificates, but the KGC knows every private key. Key escrow.", options: { fontSize: 12.5, color: BODY } },
  ], { x: 4.8, y: 1.9, w: 3.7, h: 1.0, isTextBox: true, margin: 0, fontFace: SANS });
  s.addText([
    { text: "Certificate-less", options: { bold: true, fontSize: 16, color: FIXED, breakLine: true } },
    { text: "Split the key: KGC issues a partial key, the user adds a secret value.", options: { fontSize: 12.5, color: BODY } },
  ], { x: 8.9, y: 1.9, w: 3.7, h: 1.0, isTextBox: true, margin: 0, fontFace: SANS });

  card(s, 0.6, 3.35, 12.1, 1.75, "FBEEED");
  s.addText("The price of removing certificates", {
    x: 1.0, y: 3.58, w: 11.3, h: 0.34, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 15, bold: true, color: BROKEN });
  s.addText("A certificate-less public key travels with nothing attesting that it belongs to the claimed identity. Defending against an adversary who SUBSTITUTES a public key is therefore the defining security obligation of the design. It is formalised as the Type-1 adversary, and it is not optional.",
    { x: 1.0, y: 3.98, w: 11.3, h: 0.95, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 13.5, color: BODY, lineSpacingMultiple: 1.2 });

  mono(s, 0.6, 5.4, 12.1, 0.92, [
    "The paper, Section 5.2, arguing resistance to the stolen verifier table attack:",
    '   "both the TA side ... and the user side ... do not require a check list."',
  ], { size: 12.5 });
  footer(s, "In other words: a verifier accepts whatever public key arrives in the packet. Nothing checks it.");
  s.addNotes("This slide sets up everything. Certificate-less removes certificates, so nothing binds a public key to an identity except the scheme's own algebra. The paper states outright that no party keeps a check list.");

  // --- 4 method
  s = light(p);
  title(s, "How we worked", "implement first, attack second -- so that a finding is the scheme's fault and not ours");
  const steps = [
    ["1", "Formalise", "Transcribe all eight algorithms. Record every ambiguity: seven of them, D1 to D7."],
    ["2", "Implement", "Reference implementation, two curves, zero dependencies."],
    ["3", "Validate", "Prove OUR code is correct before attacking: honest signatures verify, tampering is rejected, tracing works."],
    ["4", "Attack", "Work the algebra of equation (6), then turn each attack into runnable code with a verdict."],
    ["5", "Instrument", "Count operations by executing the code, not by squinting at equations."],
  ];
  steps.forEach((st, i) => {
    const y = 1.82 + i * 0.94;
    badge(s, 0.7, y, st[0], i === 2 ? FIXED : COOL, 0.58);
    s.addText(st[1], { x: 1.5, y: y + 0.02, w: 2.2, h: 0.34, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 15, bold: true, color: INK });
    s.addText(st[2], { x: 3.7, y: y + 0.02, w: 9.0, h: 0.6, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12.5, color: BODY, lineSpacingMultiple: 1.12 });
  });
  footer(s, "Step 3 matters: without it, an apparent attack could just be a bug in our own implementation.");
  s.addNotes("Emphasise step 3 if asked. We validated our implementation before attacking it.");

  // --- 5 root cause
  s = dark(p);
  s.addText("The root cause", { x: 0.7, y: 0.45, w: 11.9, h: 0.7, isTextBox: true, margin: 0,
    fontFace: HEAD, fontSize: 34, bold: true, color: PAPER });
  s.addText("one paragraph, and it carries the whole project", { x: 0.7, y: 1.14, w: 11.9, h: 0.34,
    isTextBox: true, margin: 0, fontFace: SANS, fontSize: 14, color: "8E9AB8", italic: true });

  mono(s, 0.7, 1.75, 11.9, 1.3, [
    "Verification, equation (6):",
    "",
    "     S*P  =  h*R  +  vpk + Q_ID + h0*Ppub          h0 = H2(ID || Q_ID)",
  ], { fill: INK2, size: 14 });

  const facts = [
    ["Nothing certifies vpk", "The paper says so itself. A verifier accepts whatever arrives."],
    ["h0 does not depend on vpk", "H2 is evaluated on ID and Q_ID only."],
    ["vpk enters with coefficient 1", "It is a free additive term in the equation."],
  ];
  facts.forEach((f, i) => {
    const x = 0.7 + i * 4.0;
    card(s, x, 3.22, 3.75, 1.28, INK2);
    s.addText(f[0], { x: x + 0.25, y: 3.4, w: 3.25, h: 0.34, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 13.5, bold: true, color: BROKEN });
    s.addText(f[1], { x: x + 0.25, y: 3.76, w: 3.25, h: 0.6, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 11.5, color: "C3CADB", lineSpacingMultiple: 1.12 });
  });

  mono(s, 0.7, 4.72, 11.9, 1.62, [
    "So the attacker chooses vpk LAST:",
    "",
    "     vpk*  =  w*P  -  Q_ID  -  h0*Ppub        forcing   vpk + Q_ID + h0*Ppub  =  w*P",
    "",
    "Verification collapses to  S*P = h*R + w*P.   Set R = r*P and S = h*r + w.   Accepted.",
  ], { fill: "2A1416", size: 13, color: "F2D9D8" });
  s.addText("No circularity: vpk* is fixed before h = H3(... || vpk* || R || t) is evaluated.",
    { x: 0.7, y: 6.5, w: 11.9, h: 0.3, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: "8E9AB8", italic: true });
  s.addNotes("This is the slide to slow down on. A is the only term carrying KGC authority. Because h0 ignores vpk, the attacker picks vpk after h0 is fixed and cancels the whole bundle into a point whose discrete log he chose.");

  // --- 6 A1 recipe
  s = light(p);
  title(s, "Attack A1: universal forgery", "attacker is an outsider -- not registered, no partial key, no master key, no hard problem solved");
  const recipe = [
    "1.  Invent a pseudo-identity ID*.  Nothing lets a verifier check the TRA issued it.",
    "2.  Pick any point Q*.   Compute  h0 = H2(ID* || Q*).",
    "3.  Pick random w.       Set  vpk* = w*P - Q* - h0*Ppub.",
    "4.  Pick random r.       Set  R = r*P.",
    "5.  Compute  h = H3(M* || ID* || Q* || vpk* || R || t*).",
    "6.  Set  S = h*r + w  mod q.        Broadcast (ID*, Q*, vpk*, M*, t*, (R,S)).",
  ];
  mono(s, 0.6, 1.78, 7.5, 2.35, recipe, { size: 12, fill: INK });
  mono(s, 0.6, 4.3, 7.5, 1.1, [
    "h*R + vpk* + Q* + h0*Ppub  =  h*r*P + w*P  =  S*P",
    "                                              ACCEPTED",
  ], { size: 12.5, fill: "163024", color: "CFE9DC" });

  stat(s, 8.4, 1.9, 2.0, "3", "scalar multiplications", BROKEN);
  stat(s, 10.6, 1.9, 2.0, "7 ms", "in unoptimised Python", BROKEN);
  card(s, 8.4, 3.5, 4.3, 1.9);
  s.addText("What it destroys", { x: 8.7, y: 3.7, w: 3.8, h: 0.3, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 14, bold: true, color: INK });
  s.addText([
    { text: "Message authentication (SF-1)", options: { bullet: true, breakLine: true } },
    { text: "Non-repudiation", options: { bullet: true, breakLine: true } },
    { text: "Sybil resistance -- unlimited identities", options: { bullet: true, breakLine: true } },
    { text: "Traceability -- forged IDs trace to nothing", options: { bullet: true } },
  ], { x: 8.75, y: 4.05, w: 3.75, h: 1.25, isTextBox: true, margin: 0,
       fontFace: SANS, fontSize: 11.5, color: BODY, paraSpaceAfter: 4 });
  footer(s, "code/attacks.py  ->  results/02_attacks.txt");
  s.addNotes("Walk through the six lines. Emphasise step 3: vpk is built from public values only, and it is chosen last.");

  // --- 7 live demo
  s = dark(p);
  s.addText("It runs", { x: 0.7, y: 0.5, w: 11.9, h: 0.75, isTextBox: true, margin: 0,
    fontFace: HEAD, fontSize: 36, bold: true, color: PAPER });
  mono(s, 0.7, 1.5, 11.9, 4.0, [
    "$ python3 attacks.py",
    "",
    "  [BROKEN]  A1   Universal forgery by public key substitution",
    "  [BROKEN]  A2   Targeted impersonation of an existing vehicle (framing)",
    "  [BROKEN]  A3   Pseudo-identity binding failure (forged traceability)",
    "  [BROKEN]  A4   Unlinkability failure (static long-term public key)",
    "  [BROKEN]  A5   Aggregate coalition forgery",
    "",
    "  5 of 5 attacks succeeded.",
  ], { fill: "0C1020", size: 15, color: "F2A6A2" });
  s.addText("Run it live. No dependencies, Python 3.8+, a few seconds.",
    { x: 0.7, y: 5.72, w: 11.9, h: 0.35, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 14, color: "AEB8CF" });
  s.addText("28 unit and regression tests pin every finding, so each claim on these slides can be watched to pass.",
    { x: 0.7, y: 6.12, w: 11.9, h: 0.35, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: "6E7A99", italic: true });
  s.addNotes("DEMO SLIDE. Have a terminal open in code/ and run python3 attacks.py. This is the moment that lands.");

  // --- 8 the other four attacks
  s = light(p);
  title(s, "The other four", "each executable, each with a verdict");
  findingCard(s, 0.6, 1.78, 5.9, 1.95, "A2", BROKEN, "Targeted impersonation and framing",
    "Reuse the victim's broadcast ID and Q_ID, substitute only vpk. Our run produces an accepted vehicle-to-grid transaction that the TRA traces back to MH12AB1234 -- the victim. Money moves, blame lands on an innocent party, and the victim cannot repudiate it.");
  findingCard(s, 6.8, 1.78, 5.9, 1.95, "A3", BROKEN, "The pseudonym binds nothing",
    "beta*PID1 = k*Tpub, and k is the vehicle's own value. The mask Section 5.2 calls a TRA secret is a Diffie-Hellman value the vehicle recomputes. k sits on the on-board unit as a de-anonymisation trapdoor.");
  findingCard(s, 0.6, 3.92, 5.9, 1.95, "A4", BROKEN, "Unlinkability fails outright",
    "x is generated once per VEHICLE, and vpk = x*P rides in every message. 100 messages, 20 pseudonyms, 5 vehicles: clustering on the vpk field alone recovers exactly 5 groups, no errors, no keys, no computation.");
  findingCard(s, 6.8, 3.92, 5.9, 1.95, "A5", BROKEN, "The aggregate is forgeable too",
    "Only the sum of the S_i is checked. One participant choosing vpk_2 = w*P - A_1 - Q_2 - h_20*Ppub cancels an honest vehicle's term out of the sum. The RSU accepts an aggregate carrying that vehicle's genuine keys beside a message it never signed.");
  footer(s, "The paper never proves aggregate unforgeability at all -- Theorems 1 and 2 concern individual signatures only.");
  s.addNotes("A5 is worth a beat: the paper asserts aggregate security but never proves it.");

  // --- 9 corrected table 2
  s = light(p);
  title(s, "The paper's Table 2, corrected", "every column we could test");
  table(s, 0.6, 1.85, 12.1, [
    [hdr("Security feature"), hdr("Paper"), hdr("This work"), hdr("Evidence")],
    ["SF-1  Integrity and authentication", "satisfied", { text: "NOT satisfied", options: { bold: true, color: BROKEN } }, "A1"],
    ["SF-2  Anonymity", "satisfied", "against a passive outsider only", "see SF-4"],
    ["SF-3  Traceability and revocability", "satisfied", { text: "NOT satisfied", options: { bold: true, color: BROKEN } }, "A1, A2, A3"],
    ["SF-4  Unlinkability", "satisfied", { text: "NOT satisfied", options: { bold: true, color: BROKEN } }, "A4"],
    ["SF-5  No key escrow", "satisfied", "literally true, but vacuous", "A1"],
    ["SF-6  Resistance to common attacks", "satisfied", { text: "NOT satisfied", options: { bold: true, color: BROKEN } }, "A1, A2"],
  ], [5.3, 1.9, 3.1, 1.8], { rowH: 0.42, size: 12.5 });

  card(s, 0.6, 5.2, 12.1, 1.4);
  s.addText("Why we call SF-5 vacuous rather than false", { x: 1.0, y: 5.4, w: 11.3, h: 0.3,
    isTextBox: true, margin: 0, fontFace: SANS, fontSize: 13.5, bold: true, color: INK });
  s.addText("The KGC genuinely cannot compute sk = x + psk without x, so the literal statement holds. But escrow resistance exists to stop the KGC producing accepted messages, and via A1 the KGC can do that as easily as any outsider. A property that holds only against an attacker who declines to use the easy attack is not a security property.",
    { x: 1.0, y: 5.72, w: 11.3, h: 0.75, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: BODY, lineSpacingMultiple: 1.15 });
  s.addNotes("Being precise here rather than sweeping is what makes the rest of the table credible.");

  // --- 10 the proof
  s = light(p);
  title(s, "Why the proof did not catch it", "the scheme is broken, so Theorems 1 and 2 must be unsound -- here is exactly where");
  card(s, 0.6, 1.78, 12.1, 1.95, "FBEEED");
  badge(s, 0.95, 2.05, "!", BROKEN, 0.56);
  s.addText("The decisive defect: the public-key-replacement oracle", {
    x: 1.7, y: 2.05, w: 10.6, h: 0.34, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 16, bold: true, color: BROKEN });
  s.addText('The Type-1 game simulates key replacement as "F sets ... x_i = x\'_i" -- the simulator is handed the DISCRETE LOGARITHM of the substituted public key. A real Type-1 adversary is under no such obligation. Our A1 attacker sets vpk* = w*P - Q* - h0*Ppub and never learns dlog(vpk*), nor needs to. The proof assumes away exactly the capability the attack uses.',
    { x: 1.7, y: 2.45, w: 10.6, h: 1.1, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 13, color: BODY, lineSpacingMultiple: 1.18 });

  s.addText("Five further defects", { x: 0.6, y: 3.95, w: 12.1, h: 0.34, isTextBox: true,
    margin: 0, fontFace: SANS, fontSize: 16, bold: true, color: INK });
  const pd = [
    ["Theorem 2 conflates three problems", "Stated under ECDL, sets up something it calls ECCDH but is not, concludes with ECDL."],
    ["Create oracle has a sign error", "Sets Q_ID = a*Ppub + b*P where consistency requires b*P - a*Ppub."],
    ["Signing simulation is distinguishable", "Sets R = P for every query, i.e. r = 1 always. Real signatures have random R."],
    ["H1 is never modelled", "Absent from the parameters given to the adversary, so anonymity is never proved."],
    ["Equation (13) omits the forking factor", "Extraction needs rewinding; the bound has no forking-lemma term."],
  ];
  pd.forEach((d, i) => {
    const y = 4.38 + i * 0.5;
    s.addShape("ellipse", { x: 0.72, y: y + 0.07, w: 0.14, h: 0.14, fill: { color: BROKEN } });
    s.addText([
      { text: d[0] + "   ", options: { bold: true, color: INK } },
      { text: d[1], options: { color: MUTED } },
    ], { x: 1.05, y, w: 11.6, h: 0.4, isTextBox: true, margin: 0, fontFace: SANS, fontSize: 11.5 });
  });
  footer(s, "The adversarial model is also imported from a paper on certificate-less KEY AGREEMENT, and no EUF-CMA game for an aggregate signature appears anywhere.");
  s.addNotes("The first box is the one that matters. The other five show the proof was not carefully checked, but only the first one is load-bearing.");

  // --- 11 cost model
  s = light(p);
  title(s, "The efficiency claim, recounted", "operation counts read out of an instrumented execution, not counted by hand");
  s.addImage({ path: path.join(RES, "fig2_cost_model_corrected.png"), x: 0.6, y: 1.7, w: 7.0, h: 3.9 });
  mono(s, 7.9, 1.75, 4.8, 1.5, [
    "sign        Te.m=1, Th=1",
    "individual  Te.m=3, Te.a=3,",
    "            Th=2",
  ], { size: 12 });
  s.addText("Equation (6) performs THREE scalar multiplications -- S*P, h*R and h0*Ppub. Table 4 charges two, plus no additions and one hash.",
    { x: 7.9, y: 3.4, w: 4.8, h: 0.9, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12.5, color: BODY, lineSpacingMultiple: 1.15 });
  card(s, 7.9, 4.4, 4.8, 1.5, "FBEEED");
  s.addText("The comparison reverses", { x: 8.2, y: 4.6, w: 4.2, h: 0.3, isTextBox: true,
    margin: 0, fontFace: SANS, fontSize: 14, bold: true, color: BROKEN });
  s.addText("Kamil et al. [23] verify in 0.8859 ms. Corrected, ECLAS needs 1.3316 ms -- about 50% SLOWER than the scheme it claims to beat.",
    { x: 8.2, y: 4.95, w: 4.2, h: 0.85, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: BODY, lineSpacingMultiple: 1.15 });
  footer(s, "One point in the paper's favour: the correction makes ECLAS the CHEAPEST signer in the table. It is verification that collapses -- and verification dominates in a VANET.");
  s.addNotes("Be fair here. The correction helps them on signing. It is verification that breaks the claim, and every vehicle verifies every message it hears.");

  // --- 12 more numbers
  s = light(p);
  title(s, "Three more things that do not check out");
  findingCard(s, 0.6, 1.8, 3.85, 2.1, "D2", BROKEN, "The scheme does not run",
    "Equation (9) omits Q_ID that equations (1) and (5) include. Honestly generated aggregate signatures FAIL aggregate verification. Pinned as a regression test.");
  findingCard(s, 4.72, 1.8, 3.85, 2.1, "T4", AMBER, "Table 4 disagrees with itself",
    "Three of eighteen cells print a number that does not follow from the formula in the same cell. Horng aggregate, Cui aggregate, Xiong individual verify.");
  findingCard(s, 8.85, 1.8, 3.85, 2.1, "T5", AMBER, "Communication understated",
    "ID_i = PID1 || PID2 || T_i is charged as one group element. The real overhead is 208 bytes, not 184.");

  table(s, 0.6, 4.25, 12.1, [
    [hdr("Row"), hdr("The formula gives"), hdr("The paper prints")],
    ["Horng et al. [27], aggregate verify", "12.6330 + 4.8480n", "12.6330 + 4.4198n"],
    ["Cui et al. [13], aggregate verify", "0.8840 + 4.8553n", "6.2973n"],
    ["Xiong et al. [55], individual verify", "20.4642", "19.2262"],
  ], [5.5, 3.4, 3.2], { rowH: 0.4 });
  s.addText("The Horng discrepancy is explicable: 4.4198 = TH + Te.sm, so the small-scalar constant was used where the formula specifies the full one. We could not reconstruct the other two.",
    { x: 0.6, y: 5.95, w: 12.1, h: 0.6, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: MUTED, italic: true, lineSpacingMultiple: 1.15 });
  s.addNotes("Also worth mentioning: the whole comparison sits at 80-bit security, which NIST disallowed after 2013.");

  // --- 13 reproduce
  s = light(p);
  title(s, "Everything reproduces from one command", "Python 3.8+, no third-party packages, a few seconds");
  mono(s, 0.6, 1.85, 7.3, 2.5, [
    "$ cd code",
    "$ python3 run_all.py",
    "",
    "  python3 attacks.py       the five attacks",
    "  python3 cost_model.py    the corrected tables",
    "  python3 tests.py         28 tests",
  ], { size: 13 });
  const files = [
    ["curve.py", "EC arithmetic with operation counters"],
    ["eclas.py", "the paper's scheme, D1-D7 documented"],
    ["attacks.py", "five attacks, each with a verdict"],
    ["cost_model.py", "corrected Tables 3, 4 and 5"],
    ["tests.py", "every finding pinned as a test"],
  ];
  files.forEach((f, i) => {
    const y = 1.9 + i * 0.5;
    s.addText([
      { text: f[0] + "   ", options: { bold: true, color: COOL, fontFace: "Courier New" } },
      { text: f[1], options: { color: BODY } },
    ], { x: 8.3, y, w: 4.4, h: 0.42, isTextBox: true, margin: 0, fontFace: SANS, fontSize: 11.5 });
  });
  card(s, 0.6, 4.65, 12.1, 1.5, "EAF1E9");
  s.addText("Why we instrument rather than hand-count", { x: 1.0, y: 4.85, w: 11.3, h: 0.3,
    isTextBox: true, margin: 0, fontFace: SANS, fontSize: 13.5, bold: true, color: FIXED });
  s.addText("The operation counters live inside the curve arithmetic, so the corrected Table 4 is read out of a real execution. We are not asking anyone to trust that we counted the equations correctly -- the code counted them.",
    { x: 1.0, y: 5.18, w: 11.3, h: 0.8, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12.5, color: BODY, lineSpacingMultiple: 1.18 });
  s.addNotes("If asked how we know the recount is right: the counters are in the arithmetic layer and the numbers come from running the code.");

  // --- 14 next
  s = dark(p);
  s.addText("Next: ECLAS+", { x: 0.8, y: 0.7, w: 11.7, h: 0.85, isTextBox: true, margin: 0,
    fontFace: HEAD, fontSize: 38, bold: true, color: PAPER });
  s.addText("a repair, and a proof that does not assume the attack away", {
    x: 0.8, y: 1.5, w: 11.7, h: 0.36, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 15, color: "8E9AB8", italic: true });
  const nx = [
    ["F1", "Bind vpk into the KGC's implicit certificate: h0 = H2(ID || Q_ID || vpk). Makes the cancellation circular."],
    ["F2", "Move the pseudonym randomness to the TRA, so the vehicle cannot recompute the mask."],
    ["F3", "Per-pseudonym key material, derived from one seed, so nothing repeats across a rotation."],
    ["F4", "One consistent hash, and an aggregate that actually aggregates."],
  ];
  nx.forEach((n, i) => {
    const y = 2.2 + i * 0.92;
    badge(s, 0.85, y, n[0], FIXED, 0.6);
    s.addText(n[1], { x: 1.75, y: y + 0.06, w: 10.8, h: 0.7, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 13.5, color: "D6DDEB", lineSpacingMultiple: 1.15 });
  });
  mono(s, 0.85, 5.95, 11.7, 0.8, [
    "Plus: a security argument against a properly stated Type-1 adversary, benchmarks at 128-bit",
    "security, and the algebraic and encoding optimisations the original leaves on the table.",
  ], { fill: INK2, size: 12 });
  s.addNotes("Close on where we are going. The fix is small on purpose -- a minimal repair isolates the defect.");

  return p;
}

// =========================================================== END DECK
function buildEnd() {
  const p = deck();

  // --- 1 title
  let s = dark(p);
  s.addText("ECLAS+", { x: 0.9, y: 1.7, w: 11.5, h: 1.05, isTextBox: true, margin: 0,
    fontFace: HEAD, fontSize: 56, bold: true, color: PAPER });
  s.addText("Repairing a universally forgeable certificate-less aggregate signature scheme", {
    x: 0.9, y: 2.85, w: 10.8, h: 0.8, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 18, color: "AEB8CF", lineSpacingMultiple: 1.15 });
  s.addShape("rect", { x: 0.9, y: 3.85, w: 1.5, h: 0.035, fill: { color: FIXED } });
  s.addText([
    { text: "5 of 5 attacks blocked", options: { bold: true, color: PAPER, breakLine: true } },
    { text: "at zero cost to signing and verification, and 4.85x faster at aggregate verification",
      options: { color: "8E9AB8" } },
  ], { x: 0.9, y: 4.2, w: 9.5, h: 0.8, isTextBox: true, margin: 0, fontFace: SANS, fontSize: 14 });
  s.addText("End-semester submission   |   Research in Information Security   |   Topic 6   |   Team of 3", {
    x: 0.9, y: 6.35, w: 11.5, h: 0.35, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 12, color: "6E7A99" });
  s.addNotes("Part one broke it. Part two fixes it, and the fix is free.");

  // --- 2 recap
  s = light(p);
  title(s, "Where we were", "mid-semester: five attacks, one root cause");
  mono(s, 0.6, 1.75, 12.1, 1.35, [
    "S*P  =  h*R  +  vpk + Q_ID + h0*Ppub          h0 = H2(ID || Q_ID)   -- no vpk",
    "",
    "     vpk*  =  w*P - Q_ID - h0*Ppub     ->     S*P = h*R + w*P     ->     ACCEPTED",
  ], { size: 13.5 });
  const rec = [
    ["A1", "Universal forgery -- attacker needs nothing at all"],
    ["A2", "Targeted framing of a named vehicle"],
    ["A3", "Pseudonym binds nothing: beta*PID1 = k*Tpub"],
    ["A4", "Unlinkability: static vpk in every message"],
    ["A5", "Aggregate coalition forgery"],
  ];
  rec.forEach((r, i) => {
    const y = 3.35 + i * 0.62;
    badge(s, 0.7, y, r[0], BROKEN, 0.5);
    s.addText(r[1], { x: 1.4, y: y + 0.06, w: 7.2, h: 0.4, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 13, color: BODY });
  });
  card(s, 8.9, 3.3, 3.8, 3.0, "FBEEED");
  s.addText("And the numbers", { x: 9.2, y: 3.5, w: 3.2, h: 0.3, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 14, bold: true, color: BROKEN });
  s.addText([
    { text: "Verification undercounted: 3 scalar multiplications, not 2", options: { bullet: true, breakLine: true } },
    { text: "1.3316 ms, not 0.8841 -- about 50% slower than Kamil et al.", options: { bullet: true, breakLine: true } },
    { text: "3 of 18 Table 4 cells disagree with themselves", options: { bullet: true, breakLine: true } },
    { text: "208 bytes per message, not 184", options: { bullet: true, breakLine: true } },
    { text: "Equation (9) rejects honest aggregates", options: { bullet: true } },
  ], { x: 9.2, y: 3.88, w: 3.2, h: 2.3, isTextBox: true, margin: 0,
       fontFace: SANS, fontSize: 11, color: BODY, paraSpaceAfter: 5 });
  s.addNotes("Quick recap only. Do not re-derive the attack unless asked.");

  // --- 3 F1
  s = dark(p);
  s.addText("The fix is one hash input", { x: 0.7, y: 0.5, w: 11.9, h: 0.78, isTextBox: true,
    margin: 0, fontFace: HEAD, fontSize: 36, bold: true, color: PAPER });
  s.addText("F1 -- bind the vehicle public key into the KGC's implicit certificate", {
    x: 0.7, y: 1.28, w: 11.9, h: 0.34, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 15, color: "8E9AB8", italic: true });
  mono(s, 0.7, 1.85, 11.9, 1.35, [
    "original :   h_i0  =  H2( ID_i || Q_ID_i )",
    "",
    "ECLAS+   :   h_i0  =  H2( ID_i || Q_ID_i || vpk_i )",
  ], { fill: "163024", size: 15, color: "CFE9DC" });

  card(s, 0.7, 3.4, 5.85, 2.2, INK2);
  s.addText("Why it works", { x: 1.0, y: 3.62, w: 5.3, h: 0.32, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 15, bold: true, color: FIXED });
  s.addText("The forgery needs vpk* = w*P - Q_ID - h0*Ppub, computable only while h0 ignores vpk. Once vpk is an input to H2, choosing vpk requires h0 and computing h0 requires vpk. The attacker's best move is to guess h0, derive the vpk* it implies and hope the oracle agrees: probability 1/q per attempt.",
    { x: 1.0, y: 3.98, w: 5.3, h: 1.5, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: "C3CADB", lineSpacingMultiple: 1.15 });

  card(s, 6.85, 3.4, 5.75, 2.2, INK2);
  s.addText("What it costs", { x: 7.15, y: 3.62, w: 5.2, h: 0.32, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 15, bold: true, color: FIXED });
  s.addText("Nothing at signing. Nothing at verification. The only change is procedural: the vehicle hands vpk to the KGC at registration, so Vehicle-Key-Generation now runs BEFORE Partial-Private-Key-Extraction.",
    { x: 7.15, y: 3.98, w: 5.2, h: 1.1, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: "C3CADB", lineSpacingMultiple: 1.15 });
  s.addText("Blocks A1, A2 and A5.", { x: 7.15, y: 5.1, w: 5.2, h: 0.3, isTextBox: true,
    margin: 0, fontFace: SANS, fontSize: 12.5, bold: true, color: PAPER });

  s.addText("A minimal repair is better evidence than a redesign: it isolates the defect and keeps the performance comparison meaningful.",
    { x: 0.7, y: 5.85, w: 11.9, h: 0.5, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12.5, color: "8E9AB8", italic: true });
  s.addNotes("The single most important slide of the deck. One hash input closes three of the five attacks.");

  // --- 4 F2-F4
  s = light(p);
  title(s, "Three more changes", "each one closes exactly one remaining attack");
  findingCard(s, 0.6, 1.78, 12.1, 1.55, "F2", FIXED, "The TRA chooses the pseudonym randomness  ->  closes A3",
    "The TRA picks u and sets PID1 = u*P, so beta*PID1 = u*Tpub is a value the vehicle cannot compute from anything it holds. Tracing is unchanged and still needs only beta. Honest caveat: F2 alone does not stop an attacker fabricating a pseudonym that decodes to a victim -- any XOR-masked pseudonym allows that. F1 is what stops it being usable, because such an identity has no valid partial private key.");
  findingCard(s, 0.6, 3.5, 12.1, 1.3, "F3", FIXED, "Per-pseudonym key material  ->  closes A4",
    "Each pseudonym carries its own (x, vpk, Q, psk), so no field repeats across a rotation. Secret values come from one 32-byte seed via a KDF, so the on-board unit stores 32 bytes plus public material rather than one scalar per pseudonym.");
  findingCard(s, 0.6, 4.97, 12.1, 1.3, "F4", FIXED, "One consistent hash, and a real aggregate  ->  fixes D2 and D3",
    "h_i includes Q_ID everywhere, so honest aggregates verify. The aggregate is (R_1..R_n, S) rather than the full list of signatures. An optional per-round nonce binds an aggregate to one RSU -- defence in depth against cross-RSU replay, NOT required for unforgeability, and we do not present it as a security fix.");
  s.addNotes("Note the honesty in F2 and F4. Saying precisely what a change does and does not buy is what makes the rest credible.");

  // --- 5 performance changes
  s = light(p);
  title(s, "And three performance changes", "the original leaves all of this on the table");
  findingCard(s, 0.6, 1.8, 3.85, 2.3, "P1", COOL, "Fold the Ppub terms",
    "sum h_i0*Ppub = (sum h_i0)*Ppub, because scalars add mod q before a single scalar multiplication. Turns n scalar multiplications into one. The largest single saving.");
  findingCard(s, 4.72, 1.8, 3.85, 2.3, "P2", COOL, "Multi-scalar multiplication",
    "sum c_i*R_i by Straus's simultaneous windowed method, sharing doublings across all n terms rather than repeating them per term.");
  findingCard(s, 8.85, 1.8, 3.85, 2.3, "P3", COOL, "Randomised batch verification",
    "Draw d_i in [1, 2^16] per signature so errors cannot cancel between them. The original has no randomisers at all.");

  card(s, 0.6, 4.35, 12.1, 1.9, "EAF1E9");
  s.addText("A distinction the original conflates", { x: 1.0, y: 4.58, w: 11.3, h: 0.32,
    isTextBox: true, margin: 0, fontFace: SANS, fontSize: 15, bold: true, color: FIXED });
  s.addText("Verifying n INDIVIDUAL signatures together (batch) is not the same problem as verifying one COMPRESSED aggregate. Batch verification can use randomisers, because every S_i is on the wire. A compressed aggregate transmits only the sum, so randomisers cannot be applied at all and security must come from F1 -- which is exactly why A5 worked against the original. The paper's Figure 3 is about throughput, i.e. the batch case, but the algorithm it defines is the aggregate case.",
    { x: 1.0, y: 4.95, w: 11.3, h: 1.15, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12.5, color: BODY, lineSpacingMultiple: 1.18 });
  s.addNotes("This distinction is a genuine contribution and it is worth a beat. P2 is why measured speedup beats analytical speedup: Table 3 has no unit cheaper than a scalar multiplication.");

  // --- 6 all blocked
  s = dark(p);
  s.addText("All five, blocked", { x: 0.7, y: 0.5, w: 11.9, h: 0.78, isTextBox: true, margin: 0,
    fontFace: HEAD, fontSize: 36, bold: true, color: PAPER });
  mono(s, 0.7, 1.45, 11.9, 3.75, [
    "$ python3 verify_fixes.py",
    "",
    "  [BLOCKED]  A1/A2   Universal forgery and targeted framing",
    "  [BLOCKED]  A3      Pseudo-identity binding failure",
    "  [BLOCKED]  A4      Unlinkability failure",
    "  [BLOCKED]  A5      Aggregate coalition forgery",
    "  [BLOCKED]  OK      ECLAS+ still accepts honest traffic and still traces",
    "",
    "  5 of 5 checks passed.",
  ], { fill: "0C1020", size: 14.5, color: "A8DCC0" });
  s.addText("The same attack code from the mid-semester submission, re-run unchanged against ECLAS+.",
    { x: 0.7, y: 5.4, w: 11.9, h: 0.35, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 14, color: "AEB8CF" });
  s.addText("The fixed-point search runs directly: 0 collisions in 2000 attempts for A1/A2, 0 in 1500 for A5.",
    { x: 0.7, y: 5.8, w: 11.9, h: 0.35, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: "6E7A99", italic: true });
  s.addNotes("DEMO SLIDE. Run python3 verify_fixes.py live, straight after python3 attacks.py from the mid deck if both are being shown.");

  // --- 7 what we prove and what we argue
  s = light(p);
  title(s, "What we prove, and what we only argue", "the original paper's mistake was claiming more than it had -- we are not repeating it");
  card(s, 0.6, 1.8, 5.9, 2.25, "EAF1E9");
  badge(s, 0.9, 2.05, "1", FIXED, 0.54);
  s.addText("Full ECDLP reduction", { x: 1.62, y: 2.06, w: 4.7, h: 0.32, isTextBox: true,
    margin: 0, fontFace: SANS, fontSize: 15, bold: true, color: FIXED });
  s.addText([
    { text: "Type-2 (malicious KGC)", options: { bullet: true, breakLine: true } },
    { text: "Type-1 with the target public key NOT replaced", options: { bullet: true } },
  ], { x: 1.62, y: 2.46, w: 4.7, h: 0.7, isTextBox: true, margin: 0,
       fontFace: SANS, fontSize: 12, color: BODY, paraSpaceAfter: 4 });
  s.addText("Embed the challenge in vpk*, simulate signing soundly with uniform R, extract sk by forking, solve for x.",
    { x: 1.62, y: 3.16, w: 4.7, h: 0.72, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 11.5, color: MUTED, lineSpacingMultiple: 1.15 });

  card(s, 6.8, 1.8, 5.9, 2.25, "FCF5E8");
  badge(s, 7.1, 2.05, "2", AMBER, 0.54);
  s.addText("Random-oracle bound only", { x: 7.82, y: 2.06, w: 4.7, h: 0.32, isTextBox: true,
    margin: 0, fontFace: SANS, fontSize: 15, bold: true, color: AMBER });
  s.addText([
    { text: "Type-1 with the target public key REPLACED", options: { bullet: true, breakLine: true } },
    { text: "Aggregate unforgeability", options: { bullet: true } },
  ], { x: 7.82, y: 2.46, w: 4.7, h: 0.7, isTextBox: true, margin: 0,
       fontFace: SANS, fontSize: 12, color: BODY, paraSpaceAfter: 4 });
  s.addText("Pr[win] <= q_h / q. We state this as a bound, not a reduction, and we say so.",
    { x: 7.82, y: 3.16, w: 4.7, h: 0.72, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 11.5, color: MUTED, lineSpacingMultiple: 1.15 });

  mono(s, 0.6, 4.3, 12.1, 1.95, [
    "The Type-1 adversary, stated properly:",
    "",
    "   may replace any public key with an arbitrary group element,",
    "   and is NOT required to know its discrete logarithm.",
    "",
    "That clause is missing from the original proof. It is where the attack lives.",
  ], { size: 12.5 });
  s.addNotes("If asked why we do not give a tight reduction for case 2: the adversary controls vpk and we do not learn its discrete log, so the standard embedding does not go through. The ROM bound is the honest statement.");

  // --- 8 measured
  s = light(p);
  title(s, "Measured", "same arithmetic, same machine, so the relative comparison is sound");
  s.addImage({ path: path.join(RES, "fig1_verification_vs_n.png"), x: 0.6, y: 1.7, w: 7.6, h: 4.65 });
  table(s, 8.4, 1.85, 4.3, [
    [hdr("Strategy"), hdr("ms/sig")],
    ["ECLAS individual", "5.019"],
    ["ECLAS aggregate", "3.690"],
    [{ text: "ECLAS+ aggregate", options: { bold: true, color: FIXED } }, { text: "0.727", options: { bold: true, color: FIXED } }],
    [{ text: "ECLAS+ batch", options: { bold: true, color: FIXED } }, { text: "0.725", options: { bold: true, color: FIXED } }],
  ], [3.0, 1.3], { rowH: 0.4 });
  stat(s, 8.4, 4.0, 4.3, "5.07x", "faster per signature at aggregate verification, while fixing five security flaws", FIXED);
  s.addText("Batch verification costs the same as aggregate verification despite ADDING the randomisers, because they are small scalars.",
    { x: 8.4, y: 5.55, w: 4.3, h: 0.8, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 11.5, color: MUTED, lineSpacingMultiple: 1.15 });
  footer(s, "R-squared 0.996 or better on every fit. Pure Python: absolute times are not a deployability claim, the relative comparison is.");
  s.addNotes("Be upfront about the Python caveat before anyone raises it.");

  // --- 9 validation
  s = light(p);
  title(s, "The model checks out", "which is what licenses the corrected Table 4");
  table(s, 0.6, 1.85, 12.1, [
    [hdr("Curve"), hdr("Scheme"), hdr("Sign measured"), hdr("Sign predicted"), hdr("Error"), hdr("Verify measured"), hdr("Verify predicted"), hdr("Error")],
    ["secp160r1", "ECLAS", "0.646 ms", "0.634 ms", "1.8%", "2.020 ms", "2.038 ms", "-0.9%"],
    ["secp160r1", "ECLAS+", "0.642 ms", "0.634 ms", "1.2%", "2.025 ms", "2.038 ms", "-0.6%"],
    ["secp256r1", "ECLAS", "1.398 ms", "1.409 ms", "-0.8%", "4.498 ms", "4.517 ms", "-0.4%"],
    ["secp256r1", "ECLAS+", "1.409 ms", "1.409 ms", "0.0%", "4.541 ms", "4.517 ms", "0.5%"],
  ], [1.6, 1.3, 1.85, 1.85, 1.0, 1.85, 1.85, 0.8], { rowH: 0.42, size: 11.5 });

  card(s, 0.6, 4.35, 5.9, 1.9, "EAF1E9");
  s.addText("The security repair is free", { x: 0.95, y: 4.58, w: 5.2, h: 0.32, isTextBox: true,
    margin: 0, fontFace: SANS, fontSize: 15, bold: true, color: FIXED });
  s.addText("ECLAS and ECLAS+ track each other closely on every row. Four security changes, zero runtime cost.",
    { x: 0.95, y: 4.95, w: 5.2, h: 1.0, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12.5, color: BODY, lineSpacingMultiple: 1.18 });

  card(s, 6.8, 4.35, 5.9, 1.9);
  s.addText("Why this table matters", { x: 7.15, y: 4.58, w: 5.2, h: 0.32, isTextBox: true,
    margin: 0, fontFace: SANS, fontSize: 15, bold: true, color: INK });
  s.addText("Predictions use sign = Te.m + Th and verify = 3Te.m + 3Te.a + 2Th. Agreement within 1.8% is the evidence that our recount of the paper's Table 4 is right and theirs is wrong. One run; repeats move it about a point, and stayed under 3% across ours.",
    { x: 7.15, y: 4.95, w: 5.2, h: 1.0, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12.5, color: BODY, lineSpacingMultiple: 1.18 });
  s.addNotes("This is the slide that closes the loop between the mid-semester recount and the measurements.");

  // --- 10 throughput
  s = dark(p);
  s.addText("The paper misses its own requirement", { x: 0.7, y: 0.5, w: 11.9, h: 0.78,
    isTextBox: true, margin: 0, fontFace: HEAD, fontSize: 34, bold: true, color: PAPER });
  s.addText('Section 5.3.1: "in one second an RSU is expected to verify about 600-2000 messages"', {
    x: 0.7, y: 1.28, w: 11.9, h: 0.34, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 14.5, color: "8E9AB8", italic: true });

  const tp = [
    ["ECLAS, as claimed", "1768 ms", BROKEN, "1.77x over"],
    ["ECLAS, recounted", "1783 ms", BROKEN, "1.78x over"],
    ["ECLAS+ aggregate", "896 ms", FIXED, "within budget"],
    ["ECLAS+ batch", "924 ms", FIXED, "within budget"],
  ];
  tp.forEach((t, i) => {
    const x = 0.7 + i * 3.1;
    card(s, x, 1.95, 2.9, 2.5, INK2);
    s.addText(t[1], { x, y: 2.35, w: 2.9, h: 0.7, isTextBox: true, margin: 0,
      fontFace: HEAD, fontSize: 34, bold: true, color: t[2], align: "center" });
    s.addText(t[3], { x, y: 3.05, w: 2.9, h: 0.32, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12.5, bold: true, color: t[2], align: "center" });
    s.addText(t[0], { x: x + 0.2, y: 3.55, w: 2.5, h: 0.6, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: "C3CADB", align: "center", lineSpacingMultiple: 1.1 });
  });
  s.addText("Time to verify 2000 signatures, against a one-second budget", {
    x: 0.7, y: 4.6, w: 11.9, h: 0.32, isTextBox: true, margin: 0,
    fontFace: SANS, fontSize: 13, color: "8E9AB8", align: "center" });

  mono(s, 0.7, 5.15, 11.9, 1.25, [
    "The paper plots this exact curve in its own Figure 3 and does not remark that its scheme",
    "misses its own stated requirement by nearly a factor of two.  ECLAS+ clears it.",
  ], { fill: INK2, size: 13 });
  s.addNotes("Strong slide. The requirement is theirs, the curve is theirs, and their own number fails it.");

  // --- 11 final comparison
  s = light(p);
  title(s, "ECLAS+ against ECLAS", "security and cost, side by side");
  table(s, 0.6, 1.8, 12.1, [
    [hdr(""), hdr("ECLAS claimed"), hdr("ECLAS actual"), hdr("ECLAS+")],
    ["SF-1  Integrity and authentication", "yes", { text: "no  (A1)", options: { color: BROKEN, bold: true } }, { text: "yes", options: { color: FIXED, bold: true } }],
    ["SF-3  Traceability and revocability", "yes", { text: "no  (A1, A2, A3)", options: { color: BROKEN, bold: true } }, { text: "yes", options: { color: FIXED, bold: true } }],
    ["SF-4  Unlinkability", "yes", { text: "no  (A4)", options: { color: BROKEN, bold: true } }, { text: "yes", options: { color: FIXED, bold: true } }],
    ["SF-6  Resistance to common attacks", "yes", { text: "no  (A1, A2)", options: { color: BROKEN, bold: true } }, { text: "yes", options: { color: FIXED, bold: true } }],
    ["Aggregate unforgeability", "asserted", { text: "no  (A5)", options: { color: BROKEN, bold: true } }, { text: "argued", options: { color: FIXED, bold: true } }],
    ["Signing", "0.8841 ms", "0.4421 ms", "0.4421 ms"],
    ["Individual verification", "0.8841 ms", "1.3316 ms", "1.3316 ms"],
    ["Aggregate verification", "0.8841n ms", "0.8914n ms", { text: "0.4476n ms", options: { color: FIXED, bold: true } }],
    ["Bytes per message", "184", "208", { text: "132", options: { color: FIXED, bold: true } }],
  ], [4.9, 2.4, 2.6, 2.2], { rowH: 0.4, size: 12 });
  footer(s, "Analytical figures use the paper's own Table 3 constants, so they are directly comparable with its Table 4.");
  s.addNotes("Signing and individual verification are IDENTICAL between ECLAS actual and ECLAS+. That is the free-repair claim in one row.");

  // --- 12 limitations
  s = light(p);
  title(s, "What we did not do", "a project that claims no limitations invites the examiner to find them");
  const lim = [
    ["Proposition 3 is a bound, not a reduction", "The Type-1 key-replacement case gives q_h/q in the random oracle model. We do not claim a tight ECDLP reduction."],
    ["No full aggregate EUF-CMA proof", "We give the attack-specific argument only. The original gives nothing, but that is not a standard to aim at."],
    ["Pure Python", "Absolute timings are not a deployability claim. A C or Rust port over RELIC or OpenSSL would give deployable figures."],
    ["No network-level evaluation", "Cost is linear in n with R-squared above 0.996, so throughput follows arithmetically. Channel contention and loss are not modelled."],
    ["Measurement is hardware-sensitive", "Our first harness compared primitives timed early in a run against operations timed later. On a laptop that inflated them by 20%; a server hid it. Fixed by interleaving -- and flagged, because reproduction depends on it."],
    ["Two weaknesses we inherit", "The paper's CRL holds real identities RSUs cannot derive from pseudonyms; we identify this without designing a replacement. And like Schnorr, S = h*r + sk leaks sk if the nonce repeats."],
  ];
  lim.forEach((l, i) => {
    const x = 0.6 + (i % 2) * 6.15, y = 1.78 + Math.floor(i / 2) * 1.62;
    card(s, x, y, 5.85, 1.42);
    s.addText(l[0], { x: x + 0.3, y: y + 0.22, w: 5.25, h: 0.34, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 13.5, bold: true, color: INK });
    s.addText(l[1], { x: x + 0.3, y: y + 0.58, w: 5.25, h: 0.72, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 11.5, color: BODY, lineSpacingMultiple: 1.12 });
  });
  footer(s, "Each of these is stated in the report as well, not only here.");
  s.addNotes("Volunteering limitations is usually worth more marks than hiding them, and it defuses the obvious viva questions.");

  // --- 13 conclusion
  s = dark(p);
  s.addText("One sentence carries the result", { x: 0.8, y: 0.75, w: 11.7, h: 0.75,
    isTextBox: true, margin: 0, fontFace: SANS, fontSize: 17, color: "8E9AB8", italic: true });
  s.addText("The scheme never certifies the vehicle's public key, and the uncertified public key is the term that cancels the KGC's contribution out of the verification equation.",
    { x: 0.8, y: 1.6, w: 11.7, h: 1.8, isTextBox: true, margin: 0,
      fontFace: HEAD, fontSize: 30, bold: true, color: PAPER, lineSpacingMultiple: 1.18 });
  s.addText("Binding it into the KGC's implicit certificate costs one hash input and repairs everything.",
    { x: 0.8, y: 3.5, w: 11.7, h: 0.8, isTextBox: true, margin: 0,
      fontFace: HEAD, fontSize: 24, color: "A8DCC0", lineSpacingMultiple: 1.15 });

  const fin = [["5 / 5", "attacks blocked"], ["0", "runtime cost"], ["~5x", "faster aggregate"], ["132 B", "per message"]];
  fin.forEach((f, i) => {
    const x = 0.8 + i * 2.98;
    s.addText(f[0], { x, y: 4.75, w: 2.7, h: 0.62, isTextBox: true, margin: 0,
      fontFace: HEAD, fontSize: 32, bold: true, color: PAPER, align: "center" });
    s.addText(f[1], { x, y: 5.4, w: 2.7, h: 0.32, isTextBox: true, margin: 0,
      fontFace: SANS, fontSize: 12, color: "8E9AB8", align: "center" });
  });
  mono(s, 0.8, 6.0, 11.7, 0.78, [
    "$ cd code && python3 run_all.py          everything reproduces, about 45 seconds",
  ], { fill: INK2, size: 12.5 });
  s.addNotes("Close here. If there is time, offer to run run_all.py end to end.");

  return p;
}

// ---------------------------------------------------------------- write
(async () => {
  if (!process.argv.includes("--end-only"))
    await buildMid().writeFile({ fileName: path.join(__dirname, "Mid_Submission", "presentation", "Mid_Presentation.pptx") });
  await buildEnd().writeFile({ fileName: path.join(__dirname, "End_Submission", "presentation", "End_Presentation.pptx") });
  console.log("wrote deck(s)");
})();
