# legacy/

Code kept from the previous agent's research tree (`work/`, removed in
December 2026; full history in git before that).

## repacker/

The only code that ever produced a modified, verifiable member or ISO:

- `member_repacker.py` (+ `xac_repacker`, `vector_repacker`, `payload_repacker`,
  `name_repacker`, `house_repacker`, `locality_repacker`, `street_section_encoder*`):
  byte-exact reconstruction of unchanged Vatican/Monaco tile members from
  decoded structures.
- `fixed_rename_image.py`: the fixed Vatican street-rename ISO writer
  (four checked byte patches, regenerated member CRC and carrier MD5).
  Output: `outputs/restricted-rename-2026-10-27/`.
- `rename_crc_dependency.py`, `fldb_member_crc.py`: CRC dependency builder
  (the CRC itself now lives in `ntg1/fldb_crc.py`).

Many `verify_*` modules are imported as libraries, and several functions
expect research artefacts under `outputs/`. **Mine it for M2 (general disc
builder), don't extend it.** Delete it once `ntg1` has a proper writer.

Run its tests from this directory:
`python3 -m unittest test_byte_patch test_member_repacker test_fixed_rename_image`
