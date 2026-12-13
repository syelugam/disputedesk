# Decision log (judgment log)

One entry per decision. Interviewers ask "why did you build it this way?" - this file is your answer.

## Template
### YYYY-MM-DD - <decision>
- **Context:** what problem forced a choice
- **Options:** what you considered (at least two)
- **Decision:** what you chose
- **Evidence:** the eval numbers, latency, cost or failure examples that decided it
- **Revisit when:** the signal that would change your mind

## Entries
### (week 1) - Start with one prompt and a golden set
- **Context:** need a baseline before adding complexity
- **Options:** prompt-only; fine-tune; classical model
- **Decision:** prompt-only v0, measured on 100 golden disputes
- **Evidence:** fill in your v0 accuracy and macro-F1
- **Revisit when:** accuracy plateaus below the bar after prompt work
