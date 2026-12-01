# Original XAH initialization and live lookups

The original XAH initializer returns zero in both firmware images for
both generated profiles. It writes the database ready word, retains the
published FE and ETA owners, and stores the FE membership key in each
collection row. The dense and sparse profiles use the generated XAH
bytes from the previous checkpoint. The earlier stages match the
retained observations exactly and serve as corroboration.
[Independent readiness verification](../../outputs/rea-xah-generated-range-lookup-2026-11-05/ready-verification-v1.json)

The original path through 2148912 initializes the search workspace,
sets the ready word to 1 at 2148956, and points the epoch global at
pool +36. Its first native range lookup maps ID 0 and fills the range
cache. The remaining original initialization calls FE membership for
every section and writes its result at collection row +348. The two
neighboring metadata calls store 0xffff at row +344 and +346 for these
inputs. All four runs preserve the caller's saved registers and stack
and reach the original return address. The checker predicts each
captured state, including the pool, search workspace and twelve
membership stores. The inherited diagnostic, synchronization and
transport boundaries remain explicit.

The live query runs start with that returned state. They repeat 78 range
queries and 20 FE membership queries across the four runs. The
firmware returns membership keys 1 and 42, with zero for the tested
absent sections. It builds the original FE table, selects key 42,
and then switches to key 1 via the original caller's delay slot.
The exact three-instruction caller slice at 2697122 supplies the key.
Its caller stack and the outer application entry remain test inputs.
The selected row yields ORT group 3. The original cold call formats
`ED941_3.ort`, opens it through native storage, forwards its CRC and
publishes it while retaining the generated FE owner. Dense and sparse
XAH sizes move the physical ORT read to sector 35 and 34 respectively.
Each read delivers two sectors. The ORT body is reused evidence.
[Independent query verification](../../outputs/rea-xah-generated-range-lookup-2026-11-05/query-verification-v2.json)

The live range run exposes a storage constraint. A section with an empty
L1 and positive higher ranges initializes successfully, but its higher
IDs return 0xffff/0xffff. The dense profile misses 16 through 19. The
sparse profile misses 2 through 4, including the repeated query for 4.
The original section search at 2135840 uses L1 to establish section
bounds. It skips zero L1 counts when finding the next bound and uses the
header total at the end. This means a serialized range can be present
and still be unreachable through the original global lookup. The
corrected range experiment uses the separate searchable layer writer
and preserves these failures as controls.

The first readiness scout stopped at the original configuration branch
target before the harness admitted its jump table. The second reached
the native configuration store and stopped at the read-only fixture
boundary. The final runner admits that original table and seeds the
declared writable configuration cells from the firmware bytes. The
original stores produce the ready and configuration values. A separate
query checker correction accounts for the sparse case's physical transfer
length at queue +152 changing from 2048 to 4096 bytes. Native observations
were preserved.

The continuation audit covers 1,915 original locations, 165 relative
targets and 213 literal loads. The live query and native ORT audit covers
5,944 locations including the worker, 600 relative targets, 487 literal
loads and 48 observed computed transfers. Success establishes the
bounded initializer and lookup behavior on these test images. The
provider conversion, metadata semantics and both viewer checks remain
open.
