# Running Prompt Experiments in Langfuse

An experiment sends every ticket in a Langfuse dataset to **one prompt** and scores the output.

## 1. Upload the Dataset

From the project root:

```bash
uv run python scripts/upload_dataset.py
```

This uploads a stratified sample of 10 tickets to the dataset `ticketclassifier-golden-10`. Re-running does not create duplicates.

## 2. Connect Gemini in Langfuse (Once)

1. Go to **Project Settings > LLM Connections > + Project Connection**.
2. Choose **Google AI Studio** and add your Gemini API key.
3. Add `gemini-3.5-flash-lite` under custom models if it is not already listed.

## 3. Create Code Evaluators (Once)

Go to **Evaluation > Evaluators > New evaluator > Start from scratch > Code > Python**.
Create three evaluators by setting `FIELD` to `"category"`, `"priority"`, and `"clarity"`:

```python
import json

FIELD = "<FIELD>"  # category, priority, or clarity

LABELS = {
    "category": ["billing", "technical", "general"],
    "priority": ["high", "medium", "low"],
    "clarity": ["clear", "vague"],
}


def evaluate(ctx: EvaluationContext) -> EvaluationResult:
    expected = ctx.experiment.item_expected_output if ctx.experiment else None
    if isinstance(expected, str):
        expected = json.loads(expected)
    want = str(expected[FIELD]).lower() if expected and FIELD in expected else None

    answer = str(ctx.observation.output).lower()
    found = [label for label in LABELS[FIELD] if label in answer]
    predicted = found[0] if found else "?"

    score = Score(
        name=FIELD + "_match",
        value=(predicted == want),
        data_type="BOOLEAN",
        comment=predicted,
    )
    return EvaluationResult(scores=[score])
```

## 4. Run Experiments

1. Open **Datasets > `ticketclassifier-golden-10`**.
2. Click **Run experiment** -> **Configure**.
3. Pair each prompt with its matching scorer:

| Prompt | Scorer |
|---|---|
| `ticketclassifier-category` | `category_match` |
| `ticketclassifier-priority` | `priority_match` |
| `ticketclassifier-clarity` | `clarity_match` |

4. Select `gemini-3.5-flash-lite` and click **Create**.
5. Compare versions in **Experiments** and promote the best version to the `production` label.
