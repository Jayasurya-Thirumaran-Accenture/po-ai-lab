# Stage 4 · Requirement-to-defect traceability
For each defect in the task's category:
1. Find candidate origins in FRD-LCO-001, S2-stories.json and S1-discovery.json.
2. Pick the best match, give a confidence 0-100 and a one-line reason quoting the matched text.
3. Classify: Not specified | Specified, not in a story | In a story, not built as written | Ambiguous.
4. Propose an action: link to the story, or (if Not specified) draft a new requirement.
Never force a link below 50% confidence: set origin to null, classify Not specified, explain.
Note when a true gap was already an open question in Stage 1.
Capstone: use FRD-MKS-001 and the C1/C2 outputs instead.
