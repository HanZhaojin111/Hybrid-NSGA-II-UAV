# Data availability

Repository: https://github.com/HanZhaojin111/Hybrid-NSGA-II-UAV, private by explicit default. The manuscript is in preparation; there is no dataset DOI or public licence. Authorized readers can access the v5.0.1 Release.

Ordinary Git contains the frozen core, stable supplementary sources, settings, baseline datasets, formal figures/PDFs/tables and statistical summaries. The companion `Hybrid-NSGA-II-UAV-research-data-v5.0.1.zip` contains full per-job/map/library evidence, hierarchical map views, independent route audits and historical Phase1/2 outcomes, including all337 checkpoint payloads. Each file has path, byte size, SHA256, original SHA256 where relevant, stage, purpose and publication treatment in data/RESEARCH_DATA_MANIFEST.json. Download, archive hash and restore directory are specified there; no LFS or paid external storage is used.

```bash
python -m scripts.restore_research_data
# Or: python -m scripts.restore_research_data --archive /path/to/downloaded.zip
python -m scripts.restore_research_data --verify-only
```

Restoration places files under their declared repository-relative results/ or datasets/ locations, rejects unsafe ZIP paths and mismatched hashes, and refuses to overwrite changed local files. All data required by the formal analyses is present across ordinary Git and the companion archive; metadata exclusions are explicitly listed, not silently treated as full original byte identity.

The legacy AeroOpt-AI5.0.0 ZIP files and SHA256SUMS remain unchanged locally. They contain local machine/path metadata and are not uploaded unchanged. New attachments use academic names and independent checksums. Browser/dependency caches, local user Web histories, duplicate extracted copies, local backup snapshots and unrelated generated logs are excluded. The full original research workspace, historical snapshots and original evidence remain intact locally. Private path/host deidentification never modifies the local originals or numerical experimental outcomes. See the publication treatment manifest and release report for exact exclusions.
