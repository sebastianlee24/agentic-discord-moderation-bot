# Research: Message Triage

- **Decision**: Reuse pytest, the fake structured model and the spec001 node-test pattern. **Why**: fast, deterministic and already installed. **Alternative**: full graph tests add unrelated dependencies for this small suite.
- **Decision**: Isolate the existing node and routing logic only as needed. **Why**: both are nested in `graph.py`. **Alternative**: test only through the compiled graph, which also invokes unrelated agents.
- **Decision**: Use a separate opt-in live runner and reviewed synthetic data. **Why**: classification quality requires model observations while routine tests remain free. **Alternative**: live calls in pytest introduce cost and nondeterminism.
- **Decision**: Treat authority/permission handling as an explicit existing gap. **Why**: neither is supplied to the present node. **Alternative**: pretending fixture context reaches the node would produce misleading results.
