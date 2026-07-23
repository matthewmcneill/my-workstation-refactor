# Graveyard: WO4 Script Refactoring

- There were no major dead ends in this session as the requirements were highly declarative.
- A critical point learned: It's important to strictly separate the state buckets across the three phases so they don't overwrite each other. Foundation state is named `-foundation-tfstate` and workstation state is named `-workstation-tfstate` to prevent collisions.
- Also had to ensure that outputs from the user-foundation phase are queried correctly via `terraform output -raw` in `user-workstation.sh` instead of attempting to re-declare or assume the values.
