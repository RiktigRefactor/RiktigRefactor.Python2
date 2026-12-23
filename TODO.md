# To do

- Decide whether the refusals that the adversarial pass added are too wide: any Python file of the workspace that inspects stack frames refuses all three refactorings, and any that has `__del__` or a weak reference with a callback refuses Extract Method.
  Following calls by name from the function that inspects frames would refuse less.
- Decide whether an object held only by a variable that may be unassigned, such as the variable of a `for`, may be freed earlier (see H-13 in `docs/hazards.md`), or whether Extract Non-capturing Lambda / IIFE and Extract Method should refuse.
- Decide whether to support selections at module level; `execfile` with separate locals is the obstacle.
- Decide whether to allow a `break` or `continue` whose whole loop is selected.
- Support `additionalOccurrences` in Extract Variable.
