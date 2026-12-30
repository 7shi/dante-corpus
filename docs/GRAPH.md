# Graph of figures

The knowledge graph of the poem: who does something that concerns whom, with the verb, the verse, and on whose word. Its nodes are figures and
its edges come from [events](EVENTS.md), quotes, commands and nouns such as *maestro*. It is computed when it is asked for and stored
nowhere, so a corrected annotation carries over by itself. No model is involved.

```bash
uv run dante-corpus text graph inferno 5                          # one canto
uv run dante-corpus text graph inferno 5:130-138 --format json    # some verses
uv run dante-corpus graph --figure Ulisse                         # the whole poem, in about a quarter of a minute
```

```text
107.7 Gianciotto Malatesta — spegnere [defeats] → Francesca da Rimini | said by Francesca da Rimini
135.8 Paolo Malatesta — dividere (da) → Francesca da Rimini | said by Francesca da Rimini > negated
```

A line gives the position, who does it, the lemma with the role and the label, whom it concerns, and the contexts.

**An edge is not yet a fact.** The second line above says that he will *not* be parted from her. Of the 5,182 edges 3,183 are told by the poet or are
acts of speech that he tells, 1,111 are claimed by a speaker, and the other 888 are denied, wished, supposed, commanded or part of a simile. Look at
[`contexts`](#contexts) before counting edges.

## Nodes

| Figure | `key` | `label` |
|---|---|---|
| with a name | the canonical name, the same in the whole poem: `Francesca da Rimini` | the name |
| without a name | canticle, canto and position, valid in that canto only: `inferno 21:29.7` | the words that introduce it: `«un diavol nero» (29)` |

- **The poet** is `Dante`, as narrator and as traveller.
- **The travellers together** (*noi*, *ci*) are no node. Each of them has the edge: Dante, and Virgilio, Beatrice or Bernardo.
- **A group with a name** is one node (*Muse*, *Troiani*). Its members are not linked to it.
- **The reader** has no name and is another node in each canto that calls upon them.
- **Places and things** are left out. With `things` (`--things`) they are nodes too, and there are 21,113 edges.

Counting only edges between somebody and somebody, there are 882 nodes, 620 of them with a name. The graph does not list nodes by themselves, nor say
whether one is a person, a deity or a group. The category of a name is in `canto.entities()`.

## Edges

| Kind | `role` | From whom to whom | Number |
|---|---|---|---|
| Verb | `obj`, `iobj`, `obl:a`, `obl:con`, `obl:dietro`, ... as in `skel()` | who does it → whom it concerns | 2,915 |
| Quote | `addressee` | speaker → listener | 1,243 |
| Command | `imperative`, `prohibition` | who wants it → who is to do it, or not. Order, request and prayer are not told apart | 693 |
| Noun | `of` | who is something → to whom: Virgilio, *maestro*, Dante | 280 |
| Call | `vocative` | the poet → whom he calls upon outside of any quote: *O muse* | 51 |

- **The passive is turned around**, so the doer comes first. The role is then `obj`.
- **A command has two kinds of edges**: that Virgilio wants Ulisse to stay is `prohibition`; what Ulisse is to do to somebody is a verb edge with the
  context `command`.
- **Several figures** make several edges, one for each pair. Nobody has an edge to themselves.
- **Whose something is** comes from *di*, *mio*, *tuo* and from `coref` for *suo*, *loro*, *nostro* and *vostro*. Of a city or an order only the one who
  speaks for it is an owner, and mankind (*nostra vita*) has no edge.

| Field of `Edge` | Content |
|---|---|
| `canticle`, `canto`, `at` | the predicate or noun as (verse, token), or where the quote starts |
| `doer`, `other` | the two `Node`s |
| `lemma` | of the verb or noun; empty for a quote or call |
| `role`, `label` | see above and [below](#labels) |
| `contexts` | from the outermost in; empty if the poet tells it |
| `speaker` | on whose word: the speaker of the innermost quote it stands in, `None` for the poet |

`to_dict()` and `--format json` give the same fields.

### Contexts

`speech`, `negated`, `condition`, `hypothetical`, `command`, `wish`, `aim`, `content` and `compared` are explained under [events](EVENTS.md#contexts).
For a quote, command or call they are those of the act, not of what is said.

### Labels

The lemma is always there. A label is added where the verb has one meaning in that role, from the hand-edited
[`verbs.tsv`](../resources/events/verbs.tsv). A verb with several meanings (*prendere*, *fare*) has none, and neither has a command or a noun. The labels are a
convenience, not an annotation. Half of all edges have one:

| | |
|---|---|
| Speech | `speaks-to`, `addresses`, `asks`, `answers`, `tells`, `commands`, `warns`, `rebukes`, `praises`, `prophesies`, `calls`, `pleads-with`, `names` |
| Perception | `sees`, `hears`, `meets`, `recognizes` |
| Movement and giving | `guides`, `follows`, `brings`, `sends`, `gives`, `shows` |
| Force and protection | `touches`, `strikes`, `defeats`, `chases`, `punishes`, `protects`, `opposes` |
| Likeness | `compares`: *andavam com' om che torna* |

## Use

```python
from dante_corpus import canto
from dante_corpus.events import poem_graph

poem = poem_graph()                                     # a list of Edge

# What the poet tells of two figures, quotes left out
[e for e in poem if {e.doer.key, e.other.key} == {"Dante", "Matelda"} and not e.contexts and e.role != "addressee"]

# What is said of Beatrice, by whom, and claimed to be so
[(str(e.speaker), e) for e in poem if "Beatrice" in (e.doer.key, e.other.key)
 and e.contexts and all(c.kind == "speech" for c in e.contexts)]

# The verse an edge rests on
e = canto("inferno", 5).graph()[0]
canto(e.canticle, e.canto).line(e.at[0]).text
```

## How far it can be trusted

All 34 verb and speech edges of Francesca (*Inf.* 5) and Ulisse (*Inf.* 26) were read in the verse and held but for one label. So did 40 edges of nouns and
35 of commands drawn from the whole poem. Then all 985 edges of Virgilio but the quotes were read, and what was wrong was mended. The graph was also
[compared](history/events/README.md#the-rules-against-the-first-graph) with an earlier one of 5,756 edges made with a model.

Missing are:

- **Whom a verb is aimed at, if it does not say so**: *ei verranno*.
- **What is known but not said**: that the *figlio* of *Inf.* 26:94 is the son of Ulisse, or who walks ahead (*io dietro mi mossi*).
- **Who someone is said to be**: *io fui da Montefeltro*.

Where two clauses share a verb (*Beatrice in suso, e io in lei guardava*), the tree gives it two subjects, and every subject is paired with every object.
What the [events miss](EVENTS.md#what-the-rules-miss), the graph misses too.
