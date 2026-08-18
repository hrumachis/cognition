BEGIN TRANSACTION;
CREATE TABLE abstraction_parents (
    role TEXT NOT NULL,
    name TEXT NOT NULL,
    parent TEXT NOT NULL
);
CREATE TABLE abstractions (
    role TEXT NOT NULL,
    name TEXT NOT NULL,
    definition_id INTEGER NOT NULL,
    discovery_tick INTEGER NOT NULL,
    discovery_context TEXT NOT NULL,
    dl_gain REAL NOT NULL,
    discovery_occurrences INTEGER NOT NULL,
    future_reuse INTEGER NOT NULL,
    g1_reuse INTEGER NOT NULL,
    natural_future_reuse INTEGER NOT NULL,
    heldout_reuse INTEGER NOT NULL,
    execution_cost INTEGER NOT NULL,
    helped INTEGER NOT NULL,
    failed INTEGER NOT NULL,
    active INTEGER NOT NULL,
    status TEXT NOT NULL,
    behavior_class TEXT NOT NULL,
    normal_form_pretty TEXT NOT NULL,
    probation_g0_seen INTEGER NOT NULL,
    probation_contexts TEXT NOT NULL,
    future_dl_gain REAL NOT NULL,
    next_serial INTEGER,
    probation_baseline TEXT NOT NULL DEFAULT '[]',
    PRIMARY KEY (role, name)
);
CREATE TABLE archive (
    term_id INTEGER PRIMARY KEY,
    result_id INTEGER,
    status TEXT NOT NULL,
    steps INTEGER NOT NULL,
    first_tick INTEGER NOT NULL,
    frequency INTEGER NOT NULL,
    generator TEXT NOT NULL
);
INSERT INTO "archive" VALUES(1,5,'NORMAL',1,1,1,'G0');
INSERT INTO "archive" VALUES(3,1,'NORMAL',1,2,1,'G0');
INSERT INTO "archive" VALUES(13,16,'NORMAL',2,3,1,'G0');
INSERT INTO "archive" VALUES(14,6,'NORMAL',3,4,1,'G0');
INSERT INTO "archive" VALUES(15,6,'NORMAL',1,8,1,'G0');
INSERT INTO "archive" VALUES(21,14,'NORMAL',2,5,1,'G0');
INSERT INTO "archive" VALUES(31,15,'NORMAL',2,6,1,'G0');
INSERT INTO "archive" VALUES(36,4,'NORMAL',1,9,1,'G0');
INSERT INTO "archive" VALUES(37,2,'NORMAL',1,7,1,'G0');
INSERT INTO "archive" VALUES(44,10,'NORMAL',1,10,1,'G0');
CREATE TABLE behaviors (
    id INTEGER PRIMARY KEY,
    tick INTEGER NOT NULL,
    program_id INTEGER NOT NULL,
    applied_id INTEGER NOT NULL,
    outcome_id INTEGER NOT NULL,
    context_json TEXT NOT NULL,
    status TEXT NOT NULL,
    steps INTEGER NOT NULL,
    behavior_class TEXT NOT NULL,
    generator TEXT NOT NULL
);
INSERT INTO "behaviors" VALUES(1,1,1,1,1,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(2,1,1,2,2,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(3,1,1,6,6,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(4,1,1,7,7,'[1, 3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(5,1,1,8,8,'[3, 1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(6,1,1,9,5,'[1, 3, 1]','NORMAL',1,'novel','G0');
INSERT INTO "behaviors" VALUES(7,2,3,3,3,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(8,2,3,4,4,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(9,2,3,10,10,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(10,2,3,11,1,'[1, 3]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(11,2,3,12,3,'[3, 1]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(12,3,13,13,13,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(13,3,13,17,17,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(14,3,13,18,18,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(15,3,13,19,16,'[1, 3]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(16,3,13,20,22,'[3, 1]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(17,4,14,14,14,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(18,4,14,23,23,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(19,4,14,24,24,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(20,4,14,25,6,'[1, 3]','NORMAL',3,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(21,4,14,26,4,'[3, 1]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(22,5,21,21,21,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(23,5,21,27,27,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(24,5,21,28,28,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(25,5,21,29,14,'[1, 3]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(26,5,21,30,21,'[3, 1]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(27,6,31,31,31,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(28,6,31,32,32,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(29,6,31,33,33,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(30,6,31,34,15,'[1, 3]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(31,6,31,35,36,'[3, 1]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(32,7,37,37,37,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(33,7,37,38,2,'[1]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(34,7,37,39,2,'[3]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(35,8,15,15,15,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(36,8,15,40,6,'[1]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(37,8,15,41,6,'[3]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(38,9,36,36,36,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(39,9,36,42,4,'[1]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(40,9,36,43,4,'[3]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(41,10,44,44,44,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(42,10,44,45,10,'[1]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(43,10,44,46,10,'[3]','NORMAL',1,'copy_arg_0','G0');
CREATE TABLE history (
    seq INTEGER PRIMARY KEY,
    blob TEXT NOT NULL
);
INSERT INTO "history" VALUES(0,'{"library_ids": [], "parent": null, "reason": "bootstrap", "tick": 0, "version": 0}');
CREATE TABLE library_meta (
    role TEXT PRIMARY KEY,
    next_serial INTEGER NOT NULL
);
INSERT INTO "library_meta" VALUES('current',2);
INSERT INTO "library_meta" VALUES('boot',1);
CREATE TABLE meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
INSERT INTO "meta" VALUES('schema_version','6');
INSERT INTO "meta" VALUES('tick','10');
INSERT INTO "meta" VALUES('cognitive_version','0');
INSERT INTO "meta" VALUES('seed','0');
INSERT INTO "meta" VALUES('heldout','0');
INSERT INTO "meta" VALUES('source_commit','711f53b547e393719460026021b4b58e56205275');
INSERT INTO "meta" VALUES('protocol','experiment-v4');
INSERT INTO "meta" VALUES('run_commit','');
INSERT INTO "meta" VALUES('run_config_hash','');
INSERT INTO "meta" VALUES('dirty_at_start','');
INSERT INTO "meta" VALUES('proposal_model','{"gain_n": {}, "gain_sum": {}, "n_trials": 0, "n_useful": 0, "tables": {"class": {"unknown": {}}, "depth": {"1": {}}, "gain": {"11+": {}, "2-4": {}, "5-10": {}}, "kind": {"exact": {}, "schema": {}}, "learned": {"0": {}}, "occ": {"4-5": {}, "6-8": {}, "9+": {}}, "size": {"5": {}}}}');
INSERT INTO "meta" VALUES('dirty','1');
INSERT INTO "meta" VALUES('config_hash','8e6b7f1e0f670bf9e7103d45f9739f897c46c2789f39cf9b5dffdaf351587749');
INSERT INTO "meta" VALUES('limits','{"bind_cost": 2, "holdout_n": 512, "holdout_salt": "experiment-v4-size15-holdout-v1", "holdout_size": 15, "limits": {"allow_schemas": true, "checkpoint_every": 250, "max_abstractions_accepted_per_tick": 1, "max_archive_growth_per_cycle": 64, "max_candidates_per_tick": 1, "max_depth": 48, "max_generated_size": 13, "max_output_size": 128, "max_proposals_per_tick": 4, "max_reductions": 512, "max_term_size": 128, "predictor_memory": 4096, "probation_min_contexts": 2, "probation_min_helpful_programs": 2, "probation_tau": 2, "probation_window": 20, "propose_every": 10, "retire_every": 200, "status_every": 25}, "min_abstraction_size": 5, "min_dl_gain": 2, "min_occurrences": 4, "official_training_max_size": 13, "protocol": "experiment-v4", "seed": 0, "size11_raw_term_count": 3238, "size13_raw_term_count": 20134}');
CREATE TABLE predictor_blob (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL
);
INSERT INTO "predictor_blob" VALUES(1,'{"arity_log_loss_bits": 127.07936224298129, "arity_table": {"0": {"stuck": 2}, "1": {"stuck": 12}, "2": {"copy_arg_0": 10, "stuck": 10}, "3": {"copy_arg_0": 1, "novel": 8}}, "attempts": 36, "baseline_log_loss_bits": 116.94658612610189, "class_correct": 35, "exact_correct": 28, "global_counts": {"copy_arg_0": 11, "novel": 8, "stuck": 24}, "head_log_loss_bits": 124.69936497676224, "head_table": {"K": {"copy_arg_0": 10, "stuck": 7}, "S": {"copy_arg_0": 1, "novel": 8, "stuck": 17}}, "kind": "spine", "log_loss_bits": 132.09873012894369, "mix_abs": 0.3333333333333333, "mix_raw": 0.3333333333333333, "mix_schema": 0.3333333333333333, "nll_count": 43, "raw_log_loss_bits": 132.09873012894369, "raw_table": {"K:0": {"stuck": 1}, "K:1": {"stuck": 6}, "K:2": {"copy_arg_0": 10}, "S:0": {"stuck": 1}, "S:1": {"stuck": 6}, "S:2": {"stuck": 10}, "S:3": {"copy_arg_0": 1, "novel": 8}}, "schema_log_loss_bits": 132.09873012894369, "schema_table": {"K:0": {"stuck": 1}, "K:1": {"stuck": 6}, "K:2": {"copy_arg_0": 10}, "S:0": {"stuck": 1}, "S:1": {"stuck": 6}, "S:2": {"stuck": 10}, "S:3": {"copy_arg_0": 1, "novel": 8}}, "table": {"K:0": {"stuck": 1}, "K:1": {"stuck": 6}, "K:2": {"copy_arg_0": 10}, "S:0": {"stuck": 1}, "S:1": {"stuck": 6}, "S:2": {"stuck": 10}, "S:3": {"copy_arg_0": 1, "novel": 8}}, "unknown": 7}');
CREATE TABLE predictor_counts (
    spine TEXT NOT NULL,
    klass TEXT NOT NULL,
    count INTEGER NOT NULL,
    PRIMARY KEY (spine, klass)
);
INSERT INTO "predictor_counts" VALUES('S:0','stuck',1);
INSERT INTO "predictor_counts" VALUES('S:1','stuck',6);
INSERT INTO "predictor_counts" VALUES('S:2','stuck',10);
INSERT INTO "predictor_counts" VALUES('S:3','novel',8);
INSERT INTO "predictor_counts" VALUES('S:3','copy_arg_0',1);
INSERT INTO "predictor_counts" VALUES('K:0','stuck',1);
INSERT INTO "predictor_counts" VALUES('K:1','stuck',6);
INSERT INTO "predictor_counts" VALUES('K:2','copy_arg_0',10);
CREATE TABLE predictor_global (
    klass TEXT PRIMARY KEY,
    count INTEGER NOT NULL
);
INSERT INTO "predictor_global" VALUES('stuck',24);
INSERT INTO "predictor_global" VALUES('novel',8);
INSERT INTO "predictor_global" VALUES('copy_arg_0',11);
CREATE TABLE predictor_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    attempts INTEGER NOT NULL,
    exact_correct INTEGER NOT NULL,
    class_correct INTEGER NOT NULL,
    unknown INTEGER NOT NULL,
    capacity INTEGER NOT NULL,
    log_loss_bits REAL NOT NULL DEFAULT 0,
    baseline_log_loss_bits REAL NOT NULL DEFAULT 0,
    nll_count INTEGER NOT NULL DEFAULT 0
);
INSERT INTO "predictor_meta" VALUES(1,36,28,35,7,0,1.320987301289436858e+02,1.169465861261018915e+02,43);
CREATE TABLE probation (
    name TEXT PRIMARY KEY,
    blob TEXT NOT NULL
);
INSERT INTO "probation" VALUES('A0001','{"base_ids": [], "base_version": 0, "behavior_class": "stuck", "behaviors_seen": 0, "definition": {"a": {"a": {"n": "S", "t": "atom"}, "f": {"n": "K", "t": "atom"}, "t": "ap"}, "f": {"n": "S", "t": "atom"}, "t": "ap"}, "future_dl_saving": 0.0, "future_gains": [], "helpful_contexts": [], "helpful_programs": [], "helpful_uses": 0, "historical_dl_gain": 13.0, "historical_occurrences": 5, "id": "A0001", "kind": "exact", "normal_form_pretty": "S (K S)", "parents": [], "proposal_tick": 10, "seen_hashes": []}');
CREATE TABLE probation_log (
    seq INTEGER PRIMARY KEY,
    blob TEXT NOT NULL
);
CREATE TABLE rejected (
    hash TEXT PRIMARY KEY
);
CREATE TABLE search_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL
);
INSERT INTO "search_state" VALUES(1,'{"active": "G0", "enumerator": {"alphabet": ["S", "K"], "index": 8, "max_size": 13, "scanned": 14, "size": 5, "skipped_seen": 4}, "g0": {"alphabet": ["S", "K"], "index": 8, "max_size": 13, "scanned": 14, "size": 5, "skipped_seen": 4}, "g0_emitted": 10, "g1": {"index": 0, "lib_sig": []}, "g1_emitted": 0, "mode": "g0", "promotions": 0, "turn": 0}');
CREATE TABLE stats (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL
);
INSERT INTO "stats" VALUES(1,'{"abstractions_accepted": 1, "abstractions_rejected": 0, "abstractions_retired": 0, "computed_behaviors": 19, "discovery_ticks": [], "last_discovery": "", "last_discovery_tick": 0, "last_macro": "A0001", "last_macro_tick": 10, "macro_ticks": [10], "macros_promoted": 0, "macros_retired": 0, "probations_failed": 0, "probations_started": 1, "promotions": 0, "proposals_evaluated": 4, "rollbacks": 0, "terms_executed": 10, "ticks": 10, "total_reduction_steps": 29, "unique_behaviors": 43, "unique_results": 13, "unique_terms": 10}');
CREATE TABLE terms (
    id INTEGER PRIMARY KEY,
    kind TEXT NOT NULL,
    name TEXT,
    func_id INTEGER,
    arg_id INTEGER,
    body_id INTEGER,
    hash TEXT NOT NULL UNIQUE,
    size INTEGER NOT NULL,
    depth INTEGER NOT NULL
);
INSERT INTO "terms" VALUES(1,'atom','S',NULL,NULL,NULL,'de13250bbf83920337c5330e2f7ba2bfa5f0440ba8f00789f56cb032c7bd09e7',1,1);
INSERT INTO "terms" VALUES(2,'apply',NULL,1,1,NULL,'a3d92faeab44a7b3750afd7d79c6dc52f61be5d01f556296e3e2757a61f3a272',3,2);
INSERT INTO "terms" VALUES(3,'atom','K',NULL,NULL,NULL,'89392424679130db8b64e36af567f9fbcf96c262f556d49e6bd9d982ddb5864f',1,1);
INSERT INTO "terms" VALUES(4,'apply',NULL,3,1,NULL,'a437faf11654701617ea5fd9a89fe88145fa01fa1cca1d1ef8c731eb2124ed19',3,2);
INSERT INTO "terms" VALUES(5,'apply',NULL,2,4,NULL,'1e3337404db279833fd7ba93ff43d3c1adb2a32ece9dd323c36be66b29758a94',7,3);
INSERT INTO "terms" VALUES(6,'apply',NULL,1,3,NULL,'2e29383823057f0ebccc1bf45e1cb8c2060706e145c93e1b95116f9803e71523',3,2);
INSERT INTO "terms" VALUES(7,'apply',NULL,2,3,NULL,'c5f7252a611ac9ed74305cfcf78bc4885a5d6f7de10468025bdc008deabf623b',5,3);
INSERT INTO "terms" VALUES(8,'apply',NULL,6,1,NULL,'c681d16f524f562102e37879f778160bdafba05e750aed0e0ede40f7dde6b77d',5,3);
INSERT INTO "terms" VALUES(9,'apply',NULL,7,1,NULL,'f95bfeef6e9f26bbe74210ebefad7d161eed36b6f5d598ec5a4fb1dc1737038a',7,4);
INSERT INTO "terms" VALUES(10,'apply',NULL,3,3,NULL,'23ee4335f273523502ec4e1a09803393446a9219c7b1b554e210104d4aeda801',3,2);
INSERT INTO "terms" VALUES(11,'apply',NULL,4,3,NULL,'39f8edfe0f79648f8d573aaf3acdbe492a227e67b2bd3e42c2472f7ada1828bd',5,3);
INSERT INTO "terms" VALUES(12,'apply',NULL,10,1,NULL,'037f799dbf746f8c48bda995e5c6ba873f31d95298b93af746156ce40c873e19',5,3);
INSERT INTO "terms" VALUES(13,'apply',NULL,1,2,NULL,'2c5c01062ebee52b35708ef0f09a435819e8b0c3b71717ae7066bf082a6249e9',5,3);
INSERT INTO "terms" VALUES(14,'apply',NULL,1,6,NULL,'165a08c359f90ab6059c269f55ee90ad8de31916e9adae1406606326fe4f250b',5,3);
INSERT INTO "terms" VALUES(15,'apply',NULL,3,6,NULL,'1abc1c4962fa5ce66d796e6042d483aa31f445e0842d46597b530672312427b0',5,3);
INSERT INTO "terms" VALUES(16,'apply',NULL,14,15,NULL,'871d365e07ee5e01b84a0086d467ab1b1dc8b0b725640de26e0de4ea23857c8b',11,4);
INSERT INTO "terms" VALUES(17,'apply',NULL,13,1,NULL,'0c4da5079e5f181ff921ba3bb92de17b245ee9184e9fe6b4d4dfb4dbb0114d39',7,4);
INSERT INTO "terms" VALUES(18,'apply',NULL,13,3,NULL,'694007499c416154499063731367270da16c68aef5258fc4a73fc7482e6f2bd0',7,4);
INSERT INTO "terms" VALUES(19,'apply',NULL,17,3,NULL,'441945c7de1d316495333852aa523a69ab23951663899dae4671d89b80076729',9,5);
INSERT INTO "terms" VALUES(20,'apply',NULL,18,1,NULL,'823bf1a7e833e64a2733061c98c68b88669e4d0cad6947f4e03cc95da9a0a5f9',9,5);
INSERT INTO "terms" VALUES(21,'apply',NULL,1,4,NULL,'e83523ef182ef783c3b5d980550f8c47749c95749dfe06297a491c11b3c4cece',5,3);
INSERT INTO "terms" VALUES(22,'apply',NULL,21,21,NULL,'d6946aec01c1d14538ad5c891bfb56c5d145f9cbe6c4af5db3ad8285dad56970',11,4);
INSERT INTO "terms" VALUES(23,'apply',NULL,14,1,NULL,'30939ab4c3ec1eb7a6c20b9947ecddb4737052284abc80454a7bd7b5473b9dbb',7,4);
INSERT INTO "terms" VALUES(24,'apply',NULL,14,3,NULL,'8093124d45c0ca3b7c1270b73e4005b30aead744c9c78b9116a0f2cbe38347b6',7,4);
INSERT INTO "terms" VALUES(25,'apply',NULL,23,3,NULL,'fb6de10d7e4f9b07c4bea83ed7bcf0c2bc2723ca4adf25f64591039f9f85ee1d',9,5);
INSERT INTO "terms" VALUES(26,'apply',NULL,24,1,NULL,'0192844911f470d53e1b1384b58a9e9de101efb94e66be6b549da8312e4e5d1d',9,5);
INSERT INTO "terms" VALUES(27,'apply',NULL,21,1,NULL,'0629760844df8a5af32806726c8d2839ec9885b67523a374926ba325c13ec7a6',7,4);
INSERT INTO "terms" VALUES(28,'apply',NULL,21,3,NULL,'1b4853709dcba5ca362cf23e0197679ec19132cbd9b2e4220977b01b83eae3fa',7,4);
INSERT INTO "terms" VALUES(29,'apply',NULL,27,3,NULL,'aac78e1a8499243df133b15cd6e03e8546d8937f421bf55ae6d111f2862f96a2',9,5);
INSERT INTO "terms" VALUES(30,'apply',NULL,28,1,NULL,'95b8c7f5c1c504fe17672d34543983822731b42dde67aa656e2ca92d50cc4728',9,5);
INSERT INTO "terms" VALUES(31,'apply',NULL,1,10,NULL,'faf31d442b43a171b7351a524d82d46fe42c853f835ebbb4069d790f008e0992',5,3);
INSERT INTO "terms" VALUES(32,'apply',NULL,31,1,NULL,'140a5356d9b384711fd716af47750a3a0ee38a27103cc07d07be1f9fd3b5b179',7,4);
INSERT INTO "terms" VALUES(33,'apply',NULL,31,3,NULL,'d28dbfccaf1a04ebd98ec5d7bbc8b25c9ae2525cb3bd3f68f03e736044cb17ef',7,4);
INSERT INTO "terms" VALUES(34,'apply',NULL,32,3,NULL,'dac1529de8a030bd4922d2954ab0fd417e12a11ac2bb53a50e5ecfe1f2e50d4b',9,5);
INSERT INTO "terms" VALUES(35,'apply',NULL,33,1,NULL,'410ba52737cb262b6085c49d40ee4f62b78a202d0ee448be375b694a4f403e1c',9,5);
INSERT INTO "terms" VALUES(36,'apply',NULL,3,4,NULL,'3cc9106d1c8f33aa896d9dcadeb14bb1efddc20c5dba9731fe66b130fff2801c',5,3);
INSERT INTO "terms" VALUES(37,'apply',NULL,3,2,NULL,'91480a1c77cb27b924f1a855edce487649b2d3660a71c2916c6dcc68e25d637a',5,3);
INSERT INTO "terms" VALUES(38,'apply',NULL,37,1,NULL,'f29bfdc6890866c9e473b19439d47e9d4be803a10843d394a79ac8d1f9175e94',7,4);
INSERT INTO "terms" VALUES(39,'apply',NULL,37,3,NULL,'a69f2b6cdde2d540f38a6c85fbbee2a50170f69d4259fa49d9f442b7a07490e8',7,4);
INSERT INTO "terms" VALUES(40,'apply',NULL,15,1,NULL,'c5eaf0186ffaa3465c22ee019212c9a312318abdf33dc64d6ff4a7cf00575a8c',7,4);
INSERT INTO "terms" VALUES(41,'apply',NULL,15,3,NULL,'8ce89d6ac116048819ba8c70627ba9c3c7de620258c7fcf9f88688472befdc2a',7,4);
INSERT INTO "terms" VALUES(42,'apply',NULL,36,1,NULL,'4eb2c519b3c744f8538ce0c6086034ed4708db3b9656404af2e41c0b1156ebd4',7,4);
INSERT INTO "terms" VALUES(43,'apply',NULL,36,3,NULL,'63bc527f11f8162e108ecb76420331a127291ea32d73baa9e2b069674cc968a6',7,4);
INSERT INTO "terms" VALUES(44,'apply',NULL,3,10,NULL,'c92e090c391a9e013e6b3d4fca67999a5a2da75cd4f793b65e9a1e152ad5e57e',5,3);
INSERT INTO "terms" VALUES(45,'apply',NULL,44,1,NULL,'ba60d45fafe2085dd4c34b55c6ee713085e6240f362d0826a40e0f97097504a5',7,4);
INSERT INTO "terms" VALUES(46,'apply',NULL,44,3,NULL,'a82bd517ddb38b32fa59716e782c9eecf67293a5731ad3cc49e4d92a1cfc3e54',7,4);
COMMIT;
