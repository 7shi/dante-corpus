"""Who does what to whom, and on whose word: events, graph of figures and presence (`docs/EVENTS.md`).

Derived from the skeleton, the dependencies and the coreference at read time. No model is asked and nothing is stored.
"""
from .graph import Edge, Node, poem_graph
from .presence import Presence
from .reading import Arg, Call, Context, Event, Events, Pair, Saying, Tie

__all__ = ["Arg", "Call", "Context", "Edge", "Event", "Events", "Node", "Pair", "Presence", "Saying", "Tie", "poem_graph"]
