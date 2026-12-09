# Native plan under the D5 cohort cap (20 % species, 30 % genus, 40 % family)

Run: `python native_pilot.py --cohort-cap 20,30,40 --out-dir ../outputs/wp1/plans/native`
The native plan does not depend on the LiDAR surface, so this file is final for both surfaces.

- The cap is feasible. The published uncapped plan plants 97 trees. Under the cap the plan plants 80, and 17 sites move to "defer: diversity constraint". Planting fewer trees is the direct cost of D5 for the native plan.
- Largest shares of the 80 new trees: species Carpinus caroliniana, Tilia americana and Ostrya virginiana at 16 each (20 %); genus Quercus 19 (23.8 %).
- The existing-plus-new 10-20-30 rule still holds, because it is a constraint in the same model.
- The balanced plan is the published comparator and is not re-selected here. Its own tree count and species shares are reported under O5 when it is scored. Whether it should also be capped is an owner question. It is recorded in `outputs/wp1/README.md` (T9).
