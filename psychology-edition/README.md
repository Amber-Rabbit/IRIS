# IRIS · Psychology Edition (OpenAlex 1,410-Paper Spherical Dataset)

Psychology & Psychiatry adaptation inspired by [BIDS-Xu-Lab/IRIS](https://github.com/BIDS-Xu-Lab/IRIS) (MIT) and MedViz Iris 3D.

- **Data source:** OpenAlex API (CC0) — 1,410 real landmark Psychology & Psychiatry papers (1920–2024), 235 per subfield across Cognitive, Developmental, Clinical, Social, Neuroscience, and Psychometrics, with real citation counts and DOIs.
- **Projection:** Replicates IRIS's time-structured radial rule (earlier classics near each continent core, newer works radiating outward) combined with TF-IDF semantic angular sectors.
- **Output:** `data/psychology-iris-globe.json` (used by Amber Hu's Personal Website Playground).
