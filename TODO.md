# To do

- Implement Extract Method, then Extract Local Variable.
- Run an adversarial pass by a different model over Extract Non-capturing Lambda / IIFE, and answer the specification's hazard list in `docs/hazards.md`.
- Decide whether to support selections at module level; `execfile` with separate locals is the obstacle.
- Decide whether to allow a `break` or `continue` whose whole loop is selected.
