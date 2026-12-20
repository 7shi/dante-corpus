# Cross-view checks

Read the entire unit before counting arguments. For each proposed change,
identify which existing field conflicts with the clause and cite the token
owning that field.

- Separate a verb's features from those of its attached pronoun. A finite
  verb carries person and number. An infinitive or gerund has neither.
- Count pronoun components in order. A bound participant can be cited at
  its host's address. Compare an accusative with the direct object and a
  dative with the indirect object. Reflexive markers can have a nominal
  span without adding a participant.
- Make a dedicated pass over passive auxiliaries and subjects. Check the
  auxiliary, lexical participle and patient together to distinguish passive
  voice from a compound active tense. When a participle takes a passive
  subject (`nsubj:pass` or `csubj:pass`), verify that its auxiliary is
  labeled `aux:pass` rather than plain `aux`, and that a passive reflexive
  marker uses `expl:pass`.
- A finite predicate without an overt subject normally records an implicit
  pro-drop subject at `[0,0]`. Do not flag `[0,0]` as an error unless an
  overt subject in the same unit should replace it.
- For a relative pronoun, find the role it fills inside its own clause.
  A free relative can have a different role in the matrix clause.
- A clausal complement in the predicate record must cite a predicate.
  A bare nonverbal secondary complement can remain an attribute even when
  attached as an open complement in the dependency tree.
- A title can belong to a nominal phrase without belonging to a personal
  name. Check the syntactic head and the mention boundaries independently.
