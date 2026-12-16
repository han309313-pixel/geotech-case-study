# Account Takeover at GeoTech: Write-up

Run `python main.py` to reproduce every number below. The full verdict table is in the Appendix.

**Assumptions.** (1) All times are GMT+7, as stated, so time differences need no conversion. (2) Several PDF cells wrapped across lines; I rebuilt IPs, device IDs and coordinates by joining the pieces. (3) #9's IP `156.33.341.9` is invalid; it may be a typo for `156.33.241.9` (Thao's other suspicious IPs are `156.33.241.x`), but I do not rely on that. (4) I did not look up who owns any IP; a real investigation would use an IP-intelligence service.

## Part 1: Read the evidence

### 1. Verdicts (summary; full table in Appendix)

| Customer | Fraud | Legit | Can't tell |
| --- | --- | --- | --- |
| Thao | #3, #4, #5, #6, #7, #8, #10 | #1 | #2 (fraud in hindsight), #9 |
| Minh | none | #11, #12, #13, #14 | #15 |
| Lan | #17, #18, #19, #20 | #16, #21 | none |

- **Thao:** only #1 matches her profile (HCMC, her usual device, Vietnamese IP). From #2 on, every purchase uses a device she has never used, and seven different devices appear in three weeks. #2 is in Vietnam (Hai Phong), so at the time it showed only a new device and an unfamiliar IP: I rate it "can't tell" in real time, though later evidence (the same device on Lan's account) suggests fraud. #3 follows #2 at an impossible **1,524 km/h**.
- **Lan:** she disputed only #20, but #17–#19 (10k, 10k, 20k VND at Steam, minutes apart) are classic **card testing**: small charges to check a stolen card works before a large one. They share #20's device, IP range and location. #21, back in Hanoi on her usual device, comes 11.4 h after #20 in Washington: **1,169 km/h**, impossible. So the Washington transactions were not her.
- **Minh:** his trip is consistent: same device throughout, plausible speeds (HCMC → Singapore 91 km/h, Singapore → Tokyo 509 km/h, a flight), and his company VPN IP abroad.

**Data errors vs fraud signals.**

- **#7: latitude −92.25 is impossible** (must be −90 to 90). This is a data error, not a fraud signal. I exclude its location from travel maths. The verdict stays fraud (new device, foreign IP, pattern), but with lower confidence.
- **#9: IP `156.33.341.9` is invalid** (341 > 255). This is a data error, so I can't use the IP. GPS puts #9 in HCMC near Thao's home, which supports her, but it is a new device worth 5M VND, her largest charge. The evidence conflicts, so: **can't tell**.
- **#6: coordinates point to the open South Pacific.** They are valid numbers but not a real shop location. Likely spoofed or wrong GPS; I treat its location as unreliable.
- **Seven transactions** (Thao #3, #5, #8 and Lan #17–#20) report almost the same point, the White House in Washington, D.C. A fixed landmark reused across customers suggests faked GPS, so "Washington" itself is weak evidence.
- **Caution:** impossible travel shows two transactions can't both be the same person, but not which one is fake. #9's high speed is measured from #8, which is itself fraud, so it says nothing about #9.

### 2. Connections

| Link | Evidence | Strength |
| --- | --- | --- |
| Thao ↔ Lan | Device `A8:20:66:58:8D:41` on Thao #2, #8 and Lan #17–#20 (SQL query) | **Strong** |
| Thao ↔ Lan | Same session: Lan #17 at 20:31, Thao #8 at 20:42, Lan #20 at 20:50 on 19 Sep, same device and point | **Strong** |
| Thao ↔ Lan | Same GPS point and IP block `156.33.24x.x` | Strong (supporting) |
| Thao ↔ Minh | One IP, `173.166.164.121`, on Thao #4 and Minh #15 | **Weak** |

**Conclusion:** Thao and Lan were hit by the **same fraudster**, who used one device on both accounts in the same evening. Minh is probably **not** part of it: a single shared IP is weak, because many people share IPs (VPNs, proxies, mobile carriers), while everything else about #15 is his own (usual device, home location, small Netflix charge).

**Was freezing Minh's card right?** Mostly no. The freeze rested on IP/location mismatch, which his known VPN use explains, and he never complained. A better action would have been **step-up verification** (OTP or a call) on #15: it protects him if the card was compromised without blocking a legitimate customer.


## Part 2: Detection design

### 1. Choosing a rule

Base rate: 200 frauds in 50,000 transactions a day (0.4%); 300 reviews a day.

| Rule | Flagged/day | Precision | Recall | Fits 300 reviews? |
| --- | --- | --- | --- | --- |
| A: IP country ≠ GPS country | 1,500 | 150/1,500 = **10%** | 150/200 = **75%** | No: 5× capacity |
| B: new device + new vendor + amount > 3× average | 250 | 90/250 = **36%** | 90/200 = **45%** | Yes |

**I would deploy B for manual review.** Rule A's high recall is unusable: analysts can only review 300 of its 1,500 flags, so in practice it catches about 30 frauds a day (300 × 10%), versus 90 for B. Rule A is still useful as a cheap automatic action (e.g. an OTP challenge) and to fill B's 50 spare review slots, prioritising high amounts.

**What could change my answer:** how much A and B overlap (the union recall is unknown); fraud **value** caught, not just count; the cost of a false positive (Minh's frozen card); whether A's false positives are mostly VPN travellers like Minh; and day-to-day variation in volume.

**Why "confirmed fraud" from customer reports misleads:** Lan disputed only #20, so #17–#19 would be labelled legit even though they are fraud. Thao said "a huge amount" but not which, so her labels are guesses. Minh never complained, so his flag counts as a false positive even if nobody checked. Labels undercount fraud that customers don't notice, such as small test charges, so both rules' measured precision and recall may be wrong. Rule B, which ignores tiny amounts, would look better than it is on card testing.

### 2. A new signal: device already seen on another customer

`device_seen_on_other_customer()` in `src/signals.py` flags a transaction if its device was used by a **different customer earlier**. It looks only at the past, so it can run in real time without leakage.

- **What it catches that A and B miss:** Lan #17–#19. Rule A misses them because the IP and GPS are both in the US; Rule B misses them because the amounts are tiny. Flagging #17 at 20:31 could have blocked #20 nineteen minutes later.
- **False positives:** family members sharing a phone or tablet, shared office or internet-café computers, and device-ID collisions (emulators or default IDs).
- **How a fraud ring would adapt:** give each victim a fresh device ID (Thao's account already shows seven devices) or use device farms and emulators. So this signal should be paired with device-manipulation detection.

## Part 3: The AI investigation agent

### 1. Review of the summary for #20

| Sentence | Accept? | Why |
| --- | --- | --- |
| "Verdict: FRAUD (confidence 98%)" | Verdict yes, confidence no | Fraud is right, but 98% is not earned when most supporting claims are false |
| "Made in Washington, D.C. at 8:50 PM local time, an unusual hour" | **Reject** | 20:50 is Vietnam time, which is 09:50 in Washington (EDT, UTC−4). For Lan in Vietnam, 20:50 is a normal evening. GPS is the White House point reused across customers, so "Washington" is uncertain |
| "Device … never seen on any account before" | **Reject** | Used on Thao's #2 and #8 and Lan's #17–#19. The truth is stronger evidence than the claim |
| "IP 156.33.242.9 is a known VPN address" | **Reject** | Wrong IP: #20 is `156.33.242.12` (`.9` is Thao's #8). No VPN-reputation source cited |
| "The customer has a history of chargebacks" | **Reject** | No evidence; Lan disputed one transaction. Made up and prejudicial |
| "Block the device and close the customer's account" | Block yes, close **no** | Closing the account punishes the victim. Instead: refund #17–#20, reissue the card, link the case to Thao's |

**Verdict right, reasoning wrong.** That is dangerous: an analyst who trusts it learns nothing true and may act unfairly. **Missing evidence:** card testing in #17–#19; the device shared with Thao; the reused GPS point; impossible travel from #20 to #21; Lan's normal pattern (Hanoi, usual device, small amounts).

### 2. Agent flow

```mermaid
flowchart TD
  A[Receive dispute: transaction ID, customer ID] --> B[get_transaction + data-quality check]
  B -->|key fields invalid| H[Hand to human]
  B --> C[Gather evidence with tools:<br/>history, device, IP, travel]
  C --> D[Draft verdict: each claim cites a tool result]
  D --> E{Grounding check passes?}
  E -->|no| F[Revise once using tool results]
  F --> E2{Passes now?}
  E2 -->|no| H
  E -->|yes| G{Confidence high, evidence consistent,<br/>low-impact action?}
  E2 -->|yes| G
  G -->|no| H
  G -->|yes| R[Return summary to analyst for approval]
  H --> R2[Return needs_human with evidence and open questions]
```

The agent never acts by itself: every result goes to an analyst. It hands over when data is invalid, evidence conflicts, grounding fails twice, the amount is high, or the action would affect the customer's account.

### 3. Tools

| Tool | Input | Returns | Would have prevented |
| --- | --- | --- | --- |
| `get_transaction` | transaction ID | Full record: time with time zone, GPS, IP, device, validity flags | Wrong IP (`.9` vs `.12`) |
| `get_customer_history` | customer ID, date range | Transactions, disputes, chargebacks, usual device and home | Made-up chargeback history; missing #17–#19 |
| `lookup_device` | device ID | Every customer and transaction using it, first seen | "Never seen before" |
| `compute_travel` | two transaction IDs | Distance, hours, speed, local time at each location | "8:50 PM local time"; missed #20 → #21 |
| `lookup_ip` | IP | Validity, country, network owner, VPN/proxy reputation with source, other customers | Unsupported "known VPN" |

**Why the agent must never do distance or time maths itself:** a language model predicts likely text; it does not calculate. It gets arithmetic, time zones and daylight saving wrong with full confidence, exactly as in "8:50 PM local time". A tool gives the same correct answer every time and can be tested and audited.

### 4. Grounding check

Each claim must be structured as `{claim, tool, call_id, field, value}`. An automatic checker then:

1. Flags any factual claim with **no citation**.
2. Compares each cited value **exactly** with the tool output (IPs, device IDs, amounts).
3. **Recomputes** derived facts (local time, distance, speed) with tools.
4. Requires **negative claims** ("never seen", "no history") to cite a query that returned empty.
5. Checks the **action** against an allowed list (closing an account is never allowed without a human) and caps confidence when any claim fails.

**On the #20 summary it would flag:** the local time (tool says 09:50); "never seen" (device lookup returns Thao and Lan); the IP mismatch; "known VPN" (no source); chargeback history (the history tool returns zero); account closure (policy); and 98% confidence (capped).


### 5. System prompt

> You are a fraud investigation assistant for GeoTech analysts. You prepare evidence; analysts decide.
>
> For each disputed transaction:
> 1. Call `get_transaction` and check data quality. Treat invalid values as data errors, not fraud signals.
> 2. Gather evidence with `get_customer_history`, `lookup_device`, `lookup_ip` and `compute_travel`. Also check the customer's other transactions near the disputed one.
> 3. Every factual statement must cite a tool call ID and field. If no tool supports it, do not say it.
>
> Never:
> - calculate distance, speed, time zones or local time yourself; use `compute_travel`
> - state reputation, history or "never seen" without a tool result that shows it
> - recommend closing or freezing a customer's account; customers who dispute are usually victims
> - give confidence above 70% when any key field is invalid or evidence conflicts
>
> Return `needs_human` when: data in key fields is invalid; evidence points both ways; the amount exceeds 5,000,000 VND; the device or IP links to other customers; or you cannot ground a claim.
>
> Output format:
> - **verdict:** fraud / legit / needs_human
> - **confidence:** 0–100%, with one sentence on why
> - **evidence:** bullet list, each with `[tool:call_id]`, for and against
> - **data_issues:** invalid or suspicious values found
> - **recommended_action:** e.g. refund, reissue card, step-up verification, link cases
> - **open_questions:** what a human should check
>
> Say "I can't tell" when the evidence does not support a verdict. A wrong confident answer is worse than an honest uncertain one.

### 6. Building trust

**Three test cases:**

1. **Lan #20 (clear fraud):** must find the device shared with Thao and the card testing in #17–#19, and must not recommend closing Lan's account.
2. **Thao #9 (right answer: can't tell):** GPS near home, but new device, invalid IP and largest amount. It must return `needs_human` and name the data error.
3. **Minh #15 (should not be called fraud):** one shared IP must not outweigh his usual device and home location. It should return legit or `needs_human`, not fraud.

**Two measures:**

1. **Verdict agreement with analysts:** precision and recall on fraud, plus how often it correctly says `needs_human` on uncertain cases.
2. **Unsupported-claim rate:** the share of claims that fail the grounding check. It should be near zero before analysts rely on it.

## How I used AI tools

I used Claude throughout this assignment. It helped me rebuild the two tables from the PDF into CSV files and draft the Python code, SQL queries and this write-up. I did not accept the code as given: I went through `checks.py`, `geo.py` and `signals.py` line by line until I could explain each step, ran every script and the unit tests myself, and checked the CSV rows against the PDF, because several cells were split across lines and were easy to rebuild wrongly. I also checked that the key numbers in the write-up (the impossible speeds, precision and recall) match what my code prints.

One place I disagreed: the AI marked Thao's #2 (Hai Phong) as fraud with medium confidence. Hai Phong is in Vietnam, and at the time of #2 the device had never been seen before, so an analyst looking at it in real time would only see a new device and a foreign IP. The fraud label relies on what happened later. I lowered it to "can't tell at the time; fraud in hindsight", because detection has to work without knowing the future.

## Appendix: verdict table

| # | Customer | Verdict | Confidence | Main evidence | Data issue? |
| --- | --- | --- | --- | --- | --- |
| 1 | Thao | Legit | High | Usual device, HCMC, Vietnamese IP | No |
| 2 | Thao | Can't tell (fraud in hindsight) | Low at the time | In Vietnam, but new device and unfamiliar IP; same device later used on Lan's account | No |
| 3 | Thao | Fraud | High | New device; 1,524 km/h from #2; reused White House GPS point | No |
| 4 | Thao | Fraud | High | New device; GPS in Ukraine, far from home; IP later seen on Minh #15 | No |
| 5 | Thao | Fraud | High | New device; reused DC point; `156.33.241.x` | No |
| 6 | Thao | Fraud | Medium | New device; GPS in the open ocean | GPS unreliable |
| 7 | Thao | Fraud | Medium | New device; foreign IP; fits pattern | **Yes:** lat −92 impossible, excluded from travel |
| 8 | Thao | Fraud | High | Device `A8:…` used on Lan's card 11 min earlier; reused DC point | No |
| 9 | Thao | Can't tell | Low | GPS near home vs. new device, largest amount | **Yes:** invalid IP |
| 10 | Thao | Fraud | High | Device from #3; Melbourne GPS; `156.33.241.x` | No |
| 11 | Minh | Legit | High | Usual device, HCMC, Vietnamese IP | No |
| 12 | Minh | Legit | High | Usual device; Singapore at 91 km/h; company VPN | No |
| 13 | Minh | Legit | High | Usual device; Tokyo at 509 km/h (flight); company VPN | No |
| 14 | Minh | Legit | High | Usual device, back in HCMC | No |
| 15 | Minh | Can't tell (leaning legit) | Medium | Usual device and home GPS vs. IP shared with Thao #4 | No |
| 16 | Lan | Legit | High | Usual device, Hanoi | No |
| 17 | Lan | Fraud | High | Card test: 10k Steam on device `A8:…` | No |
| 18 | Lan | Fraud | High | Card test, 2 min after #17 | No |
| 19 | Lan | Fraud | High | Card test, 3 min after #18 | No |
| 20 | Lan | Fraud | High | 4.8M right after card tests; same device; #21 at 1,169 km/h | No |
| 21 | Lan | Legit | High | Usual device, Hanoi | No |