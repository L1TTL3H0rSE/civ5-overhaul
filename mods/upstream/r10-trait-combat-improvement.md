# Initialize the combat-bonus improvement sentinel

`CvTraitEntry::m_eCombatBonusImprovement` was omitted from the constructor initializer list. Initialize it to `NO_IMPROVEMENT`, matching the field's optional improvement identity. This is an independent constructor defect in the same class of errors as `vp_state_init.patch`; a separate patch keeps its regression and provenance explicit.

Patch: `host/vp_trait_combat_improvement_init.patch`. Four fresh x64 processes instrument the actual field at the start of `CacheResults`, before assignment from the database: all 48 trait entries in every process contain -1. The instrumentation lives only in the ignored research build. Two of those processes create a B4 state and two load it, with the normal observation audit.

No balance formula, lookup fallback or serialized value is changed. This measurement establishes constructor initialization, not that the omitted initializer caused any particular historical gameplay result.
