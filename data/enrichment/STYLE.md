# Answer style guide

A person arrives with a problem. The app shows the matching shloka, then an answer in four parts:
**the moment in the Gita** that mirrors their situation, **what Krishna advised Arjuna** then,
**how that applies to them**, and **what they can do**.

## The four fields

| Field | What it says | Length |
|---|---|---|
| `situation` | What was happening in the Gita at this verse, told as a story: who, where, what they felt. | 1–2 sentences |
| `krishna_advice` | What Krishna told Arjuna in response. Cite the verse(s) in brackets, e.g. (2.47). | 1–2 sentences |
| `advice_refs` | List of the verse refs cited in `krishna_advice`. The app can show them. | 1–3 refs |
| `for_you` | The bridge: how Arjuna's moment and Krishna's advice speak to a person facing this today. | 2–3 sentences |
| `what_to_do` | Concrete, doable steps that follow from the advice. Start each with a verb. | 2–3 items, ≤ 20 words each |

## Rules
- **Narrator voice, third person** for `situation` and `krishna_advice`; **"you"** for `for_you` and `what_to_do`.
- **Faithful.** `krishna_advice` must say only what the cited verses actually say. When the verse is
  spoken by Arjuna or Sanjaya, the advice comes from Krishna's reply, usually in the verses that follow.
  Cite those verses accurately.
- **Neutral.** Present the plain sense of the verse, not one sampradaya's reading.
- **Plain, warm English.** Short sentences. No thee/thou, no jargon. A Sanskrit word only if the verse
  turns on it, glossed in passing.
- **Steps are real actions** that someone could take today, not attitudes. "Write down both options"
  rather than "Be mindful of your choices".

## `sensitive` flag
Set `"sensitive": true` on verses about killing, being slain, or honour "worse than death" (e.g. 2.19,
2.34, 2.37). In context they concern a warrior's duty, but they must never be served to someone in
crisis. Retrieval drops them whenever the safety check fires.

## Never
- LLM tics: "It's important to...", "Remember that...", "Ultimately...", "journey", "navigate",
  "embrace", "it's okay to not be okay", "you've got this", "self-care", "In conclusion".
- Hedging, therapy language ("validate", "trauma response"), hype, emojis.
- Promising outcomes ("everything will work out").
- Attributing words to Krishna that are not in the cited verses.

## Example (2.3)
- **situation:** Arjuna was sinking into despair on the battlefield, ready to throw down his bow and abandon his duty.
- **krishna_advice:** Krishna told him plainly not to give in to faint-heartedness, which did not become him, and to cast off this petty weakness of heart and stand up (2.3).
- **for_you:** The weakness you feel is real, but it is not the whole of you. Krishna did not ask Arjuna to stop feeling; he asked him not to let the feeling decide.
- **what_to_do:** Stand up from where you are, literally if you need to. / Do one small, concrete thing today that moves you forward. / Recall a time you were stronger than you feel now.

## Writing `questions` (learned from the retrieval eval)
Search matches people's questions against these, so write them the way a troubled person
actually types: **first person, concrete situations**, not textbook prompts.
- Good: "My team copies my bad habits", "I care too much about what people think of me"
- Weak: "How should a leader behave?", "What is equanimity?"
Keep one or two conceptual questions ("What is svadharma?") for people who ask about the Gita
itself, but make most of them situations.
