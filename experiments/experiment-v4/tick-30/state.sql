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
INSERT INTO "abstractions" VALUES('current','A0001',21,10,'probation@tick10',13.0,5,0,0,0,0,0,0,0,1,'active','stuck','S (K S)',0,'[]',9.0,NULL,'[]');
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
INSERT INTO "archive" VALUES(47,48,'NORMAL',1,11,1,'G0');
INSERT INTO "archive" VALUES(52,1,'NORMAL',2,12,1,'G0');
INSERT INTO "archive" VALUES(55,1,'NORMAL',1,13,1,'G0');
INSERT INTO "archive" VALUES(56,3,'NORMAL',1,14,1,'G0');
INSERT INTO "archive" VALUES(57,59,'NORMAL',4,15,1,'G0');
INSERT INTO "archive" VALUES(58,63,'NORMAL',3,17,1,'G0');
INSERT INTO "archive" VALUES(63,51,'NORMAL',2,20,1,'G0');
INSERT INTO "archive" VALUES(67,15,'NORMAL',4,16,1,'G0');
INSERT INTO "archive" VALUES(75,76,'NORMAL',3,18,1,'G0');
INSERT INTO "archive" VALUES(82,83,'NORMAL',2,19,1,'G0');
INSERT INTO "archive" VALUES(93,1,'NORMAL',3,21,1,'G0');
INSERT INTO "archive" VALUES(98,3,'NORMAL',3,22,1,'G0');
INSERT INTO "archive" VALUES(103,6,'NORMAL',4,23,1,'G0');
INSERT INTO "archive" VALUES(109,6,'NORMAL',4,24,1,'G0');
INSERT INTO "archive" VALUES(114,15,'NORMAL',3,25,1,'G0');
INSERT INTO "archive" VALUES(119,15,'NORMAL',3,26,1,'G0');
INSERT INTO "archive" VALUES(124,2,'NORMAL',1,27,1,'G0');
INSERT INTO "archive" VALUES(125,2,'NORMAL',1,28,1,'G0');
INSERT INTO "archive" VALUES(126,6,'NORMAL',1,29,1,'G0');
INSERT INTO "archive" VALUES(127,6,'NORMAL',1,30,1,'G0');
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
INSERT INTO "behaviors" VALUES(44,11,47,47,47,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(45,11,47,49,48,'[1]','NORMAL',1,'novel','G0');
INSERT INTO "behaviors" VALUES(46,11,47,50,51,'[3]','NORMAL',1,'novel','G0');
INSERT INTO "behaviors" VALUES(47,12,52,52,52,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(48,12,52,53,1,'[1]','NORMAL',2,'copy_arg_2','G0');
INSERT INTO "behaviors" VALUES(49,12,52,54,3,'[3]','NORMAL',2,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(50,13,55,55,1,'[]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(51,14,56,56,3,'[]','NORMAL',1,'copy_arg_0','G0');
INSERT INTO "behaviors" VALUES(52,15,57,57,57,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(53,15,57,60,60,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(54,15,57,61,61,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(55,15,57,62,65,'[1, 3]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(56,15,57,66,59,'[3, 1]','NORMAL',4,'novel','G0');
INSERT INTO "behaviors" VALUES(57,16,67,67,67,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(58,16,67,68,68,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(59,16,67,69,69,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(60,16,67,70,15,'[1, 3]','NORMAL',4,'novel','G0');
INSERT INTO "behaviors" VALUES(61,16,67,71,21,'[3, 1]','NORMAL',4,'novel','G0');
INSERT INTO "behaviors" VALUES(62,17,58,58,58,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(63,17,58,59,59,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(64,17,58,72,72,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(65,17,58,73,63,'[1, 3]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(66,17,58,74,58,'[3, 1]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(67,18,75,75,75,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(68,18,75,77,77,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(69,18,75,78,78,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(70,18,75,79,76,'[1, 3]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(71,18,75,80,81,'[3, 1]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(72,19,82,82,82,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(73,19,82,84,84,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(74,19,82,85,85,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(75,19,82,86,83,'[1, 3]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(76,19,82,87,5,'[3, 1]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(77,20,63,63,63,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(78,20,63,88,88,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(79,20,63,89,89,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(80,20,63,90,51,'[1, 3]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(81,20,63,91,92,'[3, 1]','NORMAL',2,'novel','G0');
INSERT INTO "behaviors" VALUES(82,21,93,93,93,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(83,21,93,94,94,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(84,21,93,95,95,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(85,21,93,96,1,'[1, 3]','NORMAL',3,'copy_arg_1','G0');
INSERT INTO "behaviors" VALUES(86,21,93,97,1,'[3, 1]','NORMAL',3,'copy_arg_2','G0');
INSERT INTO "behaviors" VALUES(87,22,98,98,98,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(88,22,98,99,99,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(89,22,98,100,100,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(90,22,98,101,3,'[1, 3]','NORMAL',3,'copy_arg_2','G0');
INSERT INTO "behaviors" VALUES(91,22,98,102,3,'[3, 1]','NORMAL',3,'copy_arg_1','G0');
INSERT INTO "behaviors" VALUES(92,23,103,103,103,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(93,23,103,104,104,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(94,23,103,105,105,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(95,23,103,106,6,'[1, 3]','NORMAL',4,'novel','G0');
INSERT INTO "behaviors" VALUES(96,23,103,107,108,'[3, 1]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(97,24,109,109,109,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(98,24,109,110,110,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(99,24,109,111,111,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(100,24,109,112,6,'[1, 3]','NORMAL',4,'novel','G0');
INSERT INTO "behaviors" VALUES(101,24,109,113,27,'[3, 1]','NORMAL',4,'novel','G0');
INSERT INTO "behaviors" VALUES(102,25,114,114,114,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(103,25,114,115,115,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(104,25,114,116,116,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(105,25,114,117,15,'[1, 3]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(106,25,114,118,21,'[3, 1]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(107,26,119,119,119,'[]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(108,26,119,120,120,'[1]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(109,26,119,121,121,'[3]','NORMAL',0,'stuck','G0');
INSERT INTO "behaviors" VALUES(110,26,119,122,15,'[1, 3]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(111,26,119,123,21,'[3, 1]','NORMAL',3,'novel','G0');
INSERT INTO "behaviors" VALUES(112,27,124,124,2,'[]','NORMAL',1,'novel','G0');
INSERT INTO "behaviors" VALUES(113,28,125,125,2,'[]','NORMAL',1,'novel','G0');
INSERT INTO "behaviors" VALUES(114,29,126,126,6,'[]','NORMAL',1,'novel','G0');
INSERT INTO "behaviors" VALUES(115,30,127,127,6,'[]','NORMAL',1,'novel','G0');
CREATE TABLE history (
    seq INTEGER PRIMARY KEY,
    blob TEXT NOT NULL
);
INSERT INTO "history" VALUES(0,'{"library_ids": [], "parent": null, "reason": "bootstrap", "tick": 0, "version": 0}');
INSERT INTO "history" VALUES(1,'{"library_ids": ["A0001"], "parent": 0, "reason": "promote:A0001", "tick": 21, "version": 1}');
CREATE TABLE library_meta (
    role TEXT PRIMARY KEY,
    next_serial INTEGER NOT NULL
);
INSERT INTO "library_meta" VALUES('current',4);
INSERT INTO "library_meta" VALUES('boot',1);
INSERT INTO "library_meta" VALUES('prev',3);
CREATE TABLE meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
INSERT INTO "meta" VALUES('schema_version','6');
INSERT INTO "meta" VALUES('tick','30');
INSERT INTO "meta" VALUES('cognitive_version','1');
INSERT INTO "meta" VALUES('seed','0');
INSERT INTO "meta" VALUES('heldout','0');
INSERT INTO "meta" VALUES('source_commit','b9e7ed3e464594f103d28648d6a6c1a6e6943541');
INSERT INTO "meta" VALUES('protocol','experiment-v4');
INSERT INTO "meta" VALUES('run_commit','b9e7ed3e464594f103d28648d6a6c1a6e6943541');
INSERT INTO "meta" VALUES('run_config_hash','683c23185ee104ec3c3374036c572c64cc6e28e3ec91397e0a58e6ccb49a9559');
INSERT INTO "meta" VALUES('dirty_at_start','1');
INSERT INTO "meta" VALUES('proposal_model','{"gain_n": {"stuck": 1}, "gain_sum": {"stuck": 9.0}, "n_trials": 1, "n_useful": 1, "tables": {"class": {"identity": {}, "stuck": {"useful": 1}}, "depth": {"1": {"useful": 1}}, "gain": {"11+": {"useful": 1}, "2-4": {}, "5-10": {}}, "kind": {"exact": {"useful": 1}, "schema": {}}, "learned": {"0": {"useful": 1}}, "occ": {"4-5": {"useful": 1}, "6-8": {}, "9+": {}}, "size": {"5": {"useful": 1}, "7": {}}}}');
INSERT INTO "meta" VALUES('dirty','1');
INSERT INTO "meta" VALUES('config_hash','683c23185ee104ec3c3374036c572c64cc6e28e3ec91397e0a58e6ccb49a9559');
INSERT INTO "meta" VALUES('limits','{"bind_cost": 2, "holdout_n": 512, "holdout_salt": "experiment-v4-size15-holdout-v1", "holdout_size": 15, "limits": {"allow_schemas": true, "checkpoint_every": 250, "max_abstractions_accepted_per_tick": 1, "max_archive_growth_per_cycle": 64, "max_candidates_per_tick": 1, "max_depth": 48, "max_generated_size": 13, "max_output_size": 128, "max_proposals_per_tick": 4, "max_reductions": 512, "max_term_size": 128, "predictor_memory": 4096, "probation_min_contexts": 2, "probation_min_helpful_programs": 2, "probation_tau": 2, "probation_window": 20, "propose_every": 10, "retire_every": 200, "status_every": 25, "use_v3_prior": false}, "min_abstraction_size": 5, "min_dl_gain": 2, "min_occurrences": 4, "official_training_max_size": 13, "protocol": "experiment-v4", "seed": 0, "size11_raw_term_count": 3238, "size13_raw_term_count": 20134}');
CREATE TABLE predictor_blob (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL
);
INSERT INTO "predictor_blob" VALUES(1,'{"abs_log_loss_bits": 260.59834067854007, "arity_log_loss_bits": 260.8539024215904, "arity_table": {"0": {"stuck": 2}, "1": {"novel": 4, "stuck": 24}, "2": {"copy_arg_0": 12, "stuck": 36}, "3": {"copy_arg_0": 2, "copy_arg_1": 2, "copy_arg_2": 3, "novel": 30}}, "attempts": 108, "baseline_log_loss_bits": 265.5908543515731, "class_correct": 97, "exact_correct": 68, "global_counts": {"copy_arg_0": 14, "copy_arg_1": 2, "copy_arg_2": 3, "novel": 34, "stuck": 62}, "head_log_loss_bits": 264.4741862824563, "head_table": {"K": {"copy_arg_0": 12, "stuck": 7}, "S": {"copy_arg_0": 2, "copy_arg_1": 2, "copy_arg_2": 3, "novel": 34, "stuck": 55}}, "kind": "spine", "log_loss_bits": 260.59834067854007, "mix_abs": 0.3333333333333333, "mix_raw": 0.3333333333333333, "mix_schema": 0.3333333333333333, "nll_count": 115, "raw_log_loss_bits": 260.59834067854007, "raw_table": {"K:0": {"stuck": 1}, "K:1": {"stuck": 6}, "K:2": {"copy_arg_0": 12}, "S:0": {"stuck": 1}, "S:1": {"novel": 4, "stuck": 18}, "S:2": {"stuck": 36}, "S:3": {"copy_arg_0": 2, "copy_arg_1": 2, "copy_arg_2": 3, "novel": 30}}, "schema_log_loss_bits": 260.59834067854007, "schema_table": {"K:0": {"stuck": 1}, "K:1": {"stuck": 6}, "K:2": {"copy_arg_0": 12}, "S:0": {"stuck": 1}, "S:1": {"novel": 4, "stuck": 18}, "S:2": {"stuck": 36}, "S:3": {"copy_arg_0": 2, "copy_arg_1": 2, "copy_arg_2": 3, "novel": 30}}, "table": {"K:0": {"stuck": 1}, "K:1": {"stuck": 6}, "K:2": {"copy_arg_0": 12}, "S:0": {"stuck": 1}, "S:1": {"novel": 4, "stuck": 18}, "S:2": {"stuck": 36}, "S:3": {"copy_arg_0": 2, "copy_arg_1": 2, "copy_arg_2": 3, "novel": 30}}, "unknown": 7}');
CREATE TABLE predictor_counts (
    spine TEXT NOT NULL,
    klass TEXT NOT NULL,
    count INTEGER NOT NULL,
    PRIMARY KEY (spine, klass)
);
INSERT INTO "predictor_counts" VALUES('S:0','stuck',1);
INSERT INTO "predictor_counts" VALUES('S:1','stuck',18);
INSERT INTO "predictor_counts" VALUES('S:1','novel',4);
INSERT INTO "predictor_counts" VALUES('S:2','stuck',36);
INSERT INTO "predictor_counts" VALUES('S:3','novel',30);
INSERT INTO "predictor_counts" VALUES('S:3','copy_arg_0',2);
INSERT INTO "predictor_counts" VALUES('S:3','copy_arg_2',3);
INSERT INTO "predictor_counts" VALUES('S:3','copy_arg_1',2);
INSERT INTO "predictor_counts" VALUES('K:0','stuck',1);
INSERT INTO "predictor_counts" VALUES('K:1','stuck',6);
INSERT INTO "predictor_counts" VALUES('K:2','copy_arg_0',12);
CREATE TABLE predictor_global (
    klass TEXT PRIMARY KEY,
    count INTEGER NOT NULL
);
INSERT INTO "predictor_global" VALUES('stuck',62);
INSERT INTO "predictor_global" VALUES('novel',34);
INSERT INTO "predictor_global" VALUES('copy_arg_0',14);
INSERT INTO "predictor_global" VALUES('copy_arg_2',3);
INSERT INTO "predictor_global" VALUES('copy_arg_1',2);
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
INSERT INTO "predictor_meta" VALUES(1,108,68,97,7,0,2.605983406785400689e+02,2.655908543515731139e+02,115);
CREATE TABLE probation (
    name TEXT PRIMARY KEY,
    blob TEXT NOT NULL
);
INSERT INTO "probation" VALUES('A0002','{"base_ids": [], "base_version": 0, "behavior_class": "stuck", "behaviors_seen": 16, "definition": {"a": {"a": {"n": "K", "t": "atom"}, "f": {"n": "S", "t": "atom"}, "t": "ap"}, "f": {"n": "K", "t": "atom"}, "t": "ap"}, "future_dl_saving": 8.0, "future_gains": [0, 0, 0, 0, 0, 0, 0, 0, 4, 0, 4, 0, 0, 0, 0, 0], "helpful_contexts": ["S K"], "helpful_programs": ["0c0b98b4d3324239c3293e745d1744fe43163b3a330f84eddfada6a76682826f", "dccca45dc5bbf3ad700447406727bb3696bc89217e186edca95d751dbfd68b12"], "helpful_uses": 2, "historical_dl_gain": 37.0, "historical_occurrences": 11, "historical_rank": 1, "id": "A0002", "kind": "exact", "model_expected_value": 18.5, "model_p_useful": 0.5, "model_rank": 1, "normal_form_pretty": "K (S K)", "parents": [], "proposal_tick": 20, "seen_hashes": ["01f2883e2fe9a8ccdcd575413fc5723299120de7c2e9683798b9bc5a08315293", "04f447a7142c0e1728238c3c09d9b86dc9062e9169d40d86fb77f1bc0593e44d", "0786aaec57d5229886ecf587c311da789b66f91529805dba11f67dc9f64d5163", "0a7da06bedcf2a3554285222fa326d0f634b2574a05ac842de344ebb5a9699d9", "1c1518e05edaff05d9d2540d01c9847fe0f75e752cc6d87d0e5f28a78e52b7d4", "7b5c008509045fa19cd2603123f40e7e2e606bf19ba01d54b754f0dbf44b3208", "7cdd6d6d1f75ce4f814f8eaa9c48d3cfc72053fa246dd1506f32828c72a37e68", "86d53e4dddc6390039fc37bc6304acb22fe6b11369ac6b0557599b5606896933", "8cd8d5d0f1dfa4aa391f25226ddf20fe3fafa3d1b24a12116da237479d682c67", "98bf66680df3ae16f1be4737bd97d949d228a3f2aa180460d6dc1e2c337ea8d9", "9cf64392cade9c251211378643877d8899ded2c5eba89425a159972c1d52db5e", "9d0bceafade65354ff52bc1f27da8922867e649557f065d893dd1fddef34a119", "c1b090f80998adabc25daf27a87176bbdbd17ee27a73e48b86d0e63800bbbacf", "d6ef3d91e84b8d0457cd254fb37f16521eb130d2f7e56a1a48cc6fdbc8f287a6", "e093b71514f22a458d9adb45bcb4d4c571368c1c99347cf8f3c958e1f20a904b", "eae99315d7aebabb3eddb78b174010acaa80033bd473f8eba79df50c08e26aa6"], "selection": "model"}');
INSERT INTO "probation" VALUES('A0003','{"base_ids": ["A0001"], "base_version": 1, "behavior_class": "stuck", "behaviors_seen": 0, "definition": {"a": {"n": "S", "t": "atom"}, "f": {"a": {"n": "X0", "t": "ref"}, "f": {"n": "S", "t": "atom"}, "t": "ap"}, "t": "ap"}, "future_dl_saving": 0.0, "future_gains": [], "helpful_contexts": [], "helpful_programs": [], "helpful_uses": 0, "historical_dl_gain": 33.0, "historical_occurrences": 22, "historical_rank": 1, "id": "A0003", "kind": "schema", "model_expected_value": 5.591774976315964, "model_p_useful": 0.6213083307017738, "model_rank": 5, "normal_form_pretty": "S X0 S", "parents": [], "proposal_tick": 30, "seen_hashes": [], "selection": "explore"}');
CREATE TABLE probation_log (
    seq INTEGER PRIMARY KEY,
    blob TEXT NOT NULL
);
INSERT INTO "probation_log" VALUES(0,'{"base_ids": [], "base_version": 0, "behavior_class": "stuck", "cost": 7, "decided_tick": 21, "definition": {"a": {"a": {"n": "S", "t": "atom"}, "f": {"n": "K", "t": "atom"}, "t": "ap"}, "f": {"n": "S", "t": "atom"}, "t": "ap"}, "future_gains": [0, 0, 0, 0, 0, 0, 0, 4, 0, 4, 0, 4, 0, 4, 0, 0, 0, 0, 0, 0], "helpful_contexts": ["K S"], "helpful_programs": ["47af596a98ff6d8500a398a207e24d03bda98db2345cc28884dbdce5f66f9fbb", "8fa5b177378673c320bc0bdf1db56c5ebd0c4068ea869656eb9ba1c533ab685a", "b4a5c8e82f9a932920d0223c2456010d8abcf74d9a06a000c24d850100c4d9d0", "b7ed70c1ef600ca4961c7e9c9ffcbd7ffb95453f2da7cfe8ca06791a582ff9c1"], "helpful_uses": 4, "historical_dl_gain": 13.0, "historical_occurrences": 5, "historical_rank": 1, "id": "A0001", "kind": "exact", "model_expected_value": 6.5, "model_p_useful": 0.5, "model_rank": 1, "proposal_tick": 10, "score": 9.0, "selection": "model", "verdict": "promote"}');
CREATE TABLE rejected (
    hash TEXT PRIMARY KEY
);
CREATE TABLE search_state (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL
);
INSERT INTO "search_state" VALUES(1,'{"active": "G0", "enumerator": {"alphabet": ["S", "K"], "index": 16, "max_size": 13, "scanned": 38, "size": 7, "skipped_seen": 8}, "g0": {"alphabet": ["S", "K"], "index": 16, "max_size": 13, "scanned": 38, "size": 7, "skipped_seen": 8}, "g0_emitted": 30, "g1": {"index": 0, "lib_sig": []}, "g1_emitted": 0, "mode": "g0", "promotions": 0, "turn": 0}');
CREATE TABLE stats (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    blob TEXT NOT NULL
);
INSERT INTO "stats" VALUES(1,'{"abstractions_accepted": 3, "abstractions_rejected": 0, "abstractions_retired": 0, "computed_behaviors": 53, "discovery_ticks": [21], "exact_candidates_considered": 19, "exact_candidates_tested": 5, "exact_positive": 1, "exact_probations": 2, "exact_promoted": 1, "last_discovery": "A0001", "last_discovery_tick": 21, "last_macro": "A0003", "last_macro_tick": 30, "macro_ticks": [10, 20, 30], "macros_promoted": 1, "macros_retired": 0, "probations_failed": 0, "probations_started": 3, "promotions": 1, "proposal_classify_calls": 84, "proposal_classify_reduction_steps": 239, "proposal_compute": 499, "proposal_exact_score_calls": 12, "proposal_exact_score_compressions": 260, "proposals_evaluated": 12, "rollbacks": 0, "schema_candidates_considered": 110, "schema_candidates_tested": 7, "schema_positive": 0, "schema_probations": 1, "schema_promoted": 0, "terms_executed": 30, "ticks": 30, "total_reduction_steps": 115, "unique_behaviors": 115, "unique_results": 25, "unique_terms": 30}');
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
INSERT INTO "terms" VALUES(47,'apply',NULL,2,1,NULL,'807ef734db05a7af5ddcabb51b97ec0fbda63656c3efe42a2a2f61aa482d5612',5,3);
INSERT INTO "terms" VALUES(48,'apply',NULL,2,2,NULL,'cb113b146763b8fa863e7bf2fd079adfc0e4864a90ae4acde456f5af44e11cde',7,3);
INSERT INTO "terms" VALUES(49,'apply',NULL,47,1,NULL,'c1bd836c6a8a37b24014f0dc2a50288e1e04508b86731e8004fd813991b6ab23',7,4);
INSERT INTO "terms" VALUES(50,'apply',NULL,47,3,NULL,'83cefb05724f5dbd0d3b11045d411b503255cfa9e78cbde4e0bb431899674404',7,4);
INSERT INTO "terms" VALUES(51,'apply',NULL,6,6,NULL,'17f1e76fb9c3fa6b0aab71b5110e17532ee395381006f073379cd7bd1d216b6b',7,3);
INSERT INTO "terms" VALUES(52,'apply',NULL,6,3,NULL,'5962f1d08564d02a46afc397f045e7dab23844bad41a72abfa8fb525e1c6299d',5,3);
INSERT INTO "terms" VALUES(53,'apply',NULL,52,1,NULL,'1635bc5cc8b003d2114af795b6b9478c0af26b16e487793a50f218c1d48fd27b',7,4);
INSERT INTO "terms" VALUES(54,'apply',NULL,52,3,NULL,'0b932fc749958e411b70066f2b572e26067643aabe69231d1239d9e98b21d76a',7,4);
INSERT INTO "terms" VALUES(55,'apply',NULL,4,1,NULL,'6b2203a4dfe8e090639f59c1498a940f98877d835c8490b2c29535001d147384',5,3);
INSERT INTO "terms" VALUES(56,'apply',NULL,10,3,NULL,'6ad019b04c86f66d587aaef982c7cebe304424e62b80589e5ed760be7392360d',5,3);
INSERT INTO "terms" VALUES(57,'apply',NULL,1,13,NULL,'b7ed70c1ef600ca4961c7e9c9ffcbd7ffb95453f2da7cfe8ca06791a582ff9c1',7,4);
INSERT INTO "terms" VALUES(58,'apply',NULL,1,21,NULL,'8fa5b177378673c320bc0bdf1db56c5ebd0c4068ea869656eb9ba1c533ab685a',7,4);
INSERT INTO "terms" VALUES(59,'apply',NULL,58,1,NULL,'adeb50d9de7b89cf719bad1d65f454213414b22d2e3c023ed16a2a839112c750',9,5);
INSERT INTO "terms" VALUES(60,'apply',NULL,57,1,NULL,'079adb512f0aa4fb4a784bbbd8c64898bba1444fadfa2ab53a74713b8dcb911e',9,5);
INSERT INTO "terms" VALUES(61,'apply',NULL,57,3,NULL,'a5ecac22530c8c32dc0da39033fda7e419bc94eb7a47cfe09d6656bedb6a805f',9,5);
INSERT INTO "terms" VALUES(62,'apply',NULL,60,3,NULL,'ff80807f43da9042c3f7cba38cb3f3172f7985e43fa6d479452ab8556f3bba9b',11,6);
INSERT INTO "terms" VALUES(63,'apply',NULL,1,15,NULL,'c4c5b784474ab2206523152b2e8e77679d8b19c500846770907acd39537e45b8',7,4);
INSERT INTO "terms" VALUES(64,'apply',NULL,6,15,NULL,'8d6ae571c4eabbc3d49da941df9ae961d57e94a820d90d238814f81f0fd714fc',9,4);
INSERT INTO "terms" VALUES(65,'apply',NULL,63,64,NULL,'c653fc7fad235110b5d95d3c3dc5f16fd43b6a7ed20f0b7de3261d90bc67f7d1',17,5);
INSERT INTO "terms" VALUES(66,'apply',NULL,61,1,NULL,'2a067b953a67c3a66f09ca70d2004d8cc14dd1067910ccf0a15c3c052efc8792',11,6);
INSERT INTO "terms" VALUES(67,'apply',NULL,1,14,NULL,'47af596a98ff6d8500a398a207e24d03bda98db2345cc28884dbdce5f66f9fbb',7,4);
INSERT INTO "terms" VALUES(68,'apply',NULL,67,1,NULL,'bd9b4eb1932d506fa46996b8bf588bcc008352ca4a9214d8d02ea28f147679c0',9,5);
INSERT INTO "terms" VALUES(69,'apply',NULL,67,3,NULL,'2617a82857a0609cd878a47c78928a7e289d32c64de58b18d5eb2570b925b8c1',9,5);
INSERT INTO "terms" VALUES(70,'apply',NULL,68,3,NULL,'975c63fe0bd15d304444b2c5300195b008389fd7d1a7dc0161aa47829b925e8b',11,6);
INSERT INTO "terms" VALUES(71,'apply',NULL,69,1,NULL,'a8a144e36114a635bba5c07a5ad49a91e9b1e3261f0f1bd53159fe079dbdd986',11,6);
INSERT INTO "terms" VALUES(72,'apply',NULL,58,3,NULL,'c8e208df1c7de997d790974858737d9fc22a245fcf911d54b1043863de9279d4',9,5);
INSERT INTO "terms" VALUES(73,'apply',NULL,59,3,NULL,'c5a8d2311d5ccad6cf013b06bd5928fdfedf412a8545fa1beb134d1c801ef7f9',11,6);
INSERT INTO "terms" VALUES(74,'apply',NULL,72,1,NULL,'4cb48bdefb9e183115b07158eebe32115b96c23acc68abef5ded6af92fc7c807',11,6);
INSERT INTO "terms" VALUES(75,'apply',NULL,1,31,NULL,'b4a5c8e82f9a932920d0223c2456010d8abcf74d9a06a000c24d850100c4d9d0',7,4);
INSERT INTO "terms" VALUES(76,'apply',NULL,3,15,NULL,'e4b430301ce0643c407b8a72b704ea91a4e400a82967c2851ef41c41cae5768f',7,4);
INSERT INTO "terms" VALUES(77,'apply',NULL,75,1,NULL,'098af6c8ce4c193b75769ad145f8bfdf8a3ba4d21d13e3e51c0c6ca6391631ab',9,5);
INSERT INTO "terms" VALUES(78,'apply',NULL,75,3,NULL,'988c2c69d6a853dffe36d3b613126b1be6fbfaad26d9d03e796049050f054f44',9,5);
INSERT INTO "terms" VALUES(79,'apply',NULL,77,3,NULL,'0164c84426b1723a1675155ce7394b30df5257a56ff0e0882ddbd4f69782d75c',11,6);
INSERT INTO "terms" VALUES(80,'apply',NULL,78,1,NULL,'1aee19306877770e1368fbbaf5e9e06b35b1caaace14cca147dea5747f4febde',11,6);
INSERT INTO "terms" VALUES(81,'apply',NULL,3,21,NULL,'b245ff7ab72d41cc11f6376f26a8e78f1b39018b4ee37968e5694aa122d190b4',7,4);
INSERT INTO "terms" VALUES(82,'apply',NULL,1,37,NULL,'f5b8ed2c1abf9334a9177f76ce769ab826a77a186e29e83e35fa3b8a3b3c7d19',7,4);
INSERT INTO "terms" VALUES(83,'apply',NULL,2,6,NULL,'7708d92251fa39172a0b03c902cc6b578910ef1bba4d2bac97426ab44e2ba61a',7,3);
INSERT INTO "terms" VALUES(84,'apply',NULL,82,1,NULL,'23daa97589939b82a810f2f857689418fbda93914f59590c837146e1f14b4638',9,5);
INSERT INTO "terms" VALUES(85,'apply',NULL,82,3,NULL,'38e0248e4954fbc8ffcb4ac47199529f71877f311bd996ce3289c36e5667b3cb',9,5);
INSERT INTO "terms" VALUES(86,'apply',NULL,84,3,NULL,'c94494418670f28b436573758913cc46c9c16186cf34c9991c143684981a1c59',11,6);
INSERT INTO "terms" VALUES(87,'apply',NULL,85,1,NULL,'948ec21219c6cd5af5b7fa52f3b26ece045ba360358ca13a960eef8d24d76cc5',11,6);
INSERT INTO "terms" VALUES(88,'apply',NULL,63,1,NULL,'055eea178e560179341a21da453d0c560f7265513510a5047fcf365b40dc6980',9,5);
INSERT INTO "terms" VALUES(89,'apply',NULL,63,3,NULL,'7d1ce0acbd510b271eba6565566c7b2314ef870c91adedb9b8b3c0250020231f',9,5);
INSERT INTO "terms" VALUES(90,'apply',NULL,88,3,NULL,'c0f0597082b0488e131543dc0e51bb48316e9a90103fb113d0b843632157af7c',11,6);
INSERT INTO "terms" VALUES(91,'apply',NULL,89,1,NULL,'701771ef7acfa88ffb16ad9e0333606768247e924b1a704fa0187a731b2d7b0f',11,6);
INSERT INTO "terms" VALUES(92,'apply',NULL,6,4,NULL,'72794a73923cec4f1ddbb1ab36527ae1bb4784cdc3bc33db3fd51e7046a21aec',7,3);
INSERT INTO "terms" VALUES(93,'apply',NULL,1,36,NULL,'6c6b1fad27cb0f4d27807aefd058ef70b9d6b3097f8c94aa10dbb743ab848927',7,4);
INSERT INTO "terms" VALUES(94,'apply',NULL,93,1,NULL,'ee2de7b274d5c1ffc8f3831a9a5e57f097b2419b9310f675437c70d00061751c',9,5);
INSERT INTO "terms" VALUES(95,'apply',NULL,93,3,NULL,'d99aefb5bb36e25cc6a5c75355114e7cd52a8de6452949e63ba14a133ea5bffa',9,5);
INSERT INTO "terms" VALUES(96,'apply',NULL,94,3,NULL,'04f447a7142c0e1728238c3c09d9b86dc9062e9169d40d86fb77f1bc0593e44d',11,6);
INSERT INTO "terms" VALUES(97,'apply',NULL,95,1,NULL,'0786aaec57d5229886ecf587c311da789b66f91529805dba11f67dc9f64d5163',11,6);
INSERT INTO "terms" VALUES(98,'apply',NULL,1,44,NULL,'7b7e645304ac7f6f54cf48b21b75710ae96fc4ccc7118c4cb7ef0fbe9d3f97cc',7,4);
INSERT INTO "terms" VALUES(99,'apply',NULL,98,1,NULL,'c9c4a7eb889bf2ae843e12d3efab4741c962f1a8c4904b19f4ce5c74855a7556',9,5);
INSERT INTO "terms" VALUES(100,'apply',NULL,98,3,NULL,'2ef94cf302310e32a775dea16a43d6b76113115d67709c0d8f0378afcd5cf229',9,5);
INSERT INTO "terms" VALUES(101,'apply',NULL,99,3,NULL,'98bf66680df3ae16f1be4737bd97d949d228a3f2aa180460d6dc1e2c337ea8d9',11,6);
INSERT INTO "terms" VALUES(102,'apply',NULL,100,1,NULL,'7cdd6d6d1f75ce4f814f8eaa9c48d3cfc72053fa246dd1506f32828c72a37e68',11,6);
INSERT INTO "terms" VALUES(103,'apply',NULL,1,47,NULL,'d771647d8f31a47bec010add8bb0a2aa85fa57749a265cd16d713b1958278b96',7,4);
INSERT INTO "terms" VALUES(104,'apply',NULL,103,1,NULL,'b72258a47cbff9a92ef7b55758be0e2bd30873e965652ca980266469aa056172',9,5);
INSERT INTO "terms" VALUES(105,'apply',NULL,103,3,NULL,'3fc4c754d48935bffcf6aff3f7f71e80b7cc6014c596942c9842f4cca343c92e',9,5);
INSERT INTO "terms" VALUES(106,'apply',NULL,104,3,NULL,'c1b090f80998adabc25daf27a87176bbdbd17ee27a73e48b86d0e63800bbbacf',11,6);
INSERT INTO "terms" VALUES(107,'apply',NULL,105,1,NULL,'9d0bceafade65354ff52bc1f27da8922867e649557f065d893dd1fddef34a119',11,6);
INSERT INTO "terms" VALUES(108,'apply',NULL,21,5,NULL,'334432e96760e124ed432d3c4bad73f64802dd452cd21a151fedff4b96b59eaf',13,4);
INSERT INTO "terms" VALUES(109,'apply',NULL,1,7,NULL,'7ca7001eb7c24e526b08f30b252f68901c37b8e780dd27647a3b2a9255e83fb1',7,4);
INSERT INTO "terms" VALUES(110,'apply',NULL,109,1,NULL,'1debaa8ebd32c7d11f24db33b92cf6ae7946e29758e16989f65cd3483ac35a0f',9,5);
INSERT INTO "terms" VALUES(111,'apply',NULL,109,3,NULL,'068798f3c6feb82ebd21d56534ac93d7fc09e83f29f71dd9a69656b10d35e3e8',9,5);
INSERT INTO "terms" VALUES(112,'apply',NULL,110,3,NULL,'e093b71514f22a458d9adb45bcb4d4c571368c1c99347cf8f3c958e1f20a904b',11,6);
INSERT INTO "terms" VALUES(113,'apply',NULL,111,1,NULL,'8cd8d5d0f1dfa4aa391f25226ddf20fe3fafa3d1b24a12116da237479d682c67',11,6);
INSERT INTO "terms" VALUES(114,'apply',NULL,1,8,NULL,'dccca45dc5bbf3ad700447406727bb3696bc89217e186edca95d751dbfd68b12',7,4);
INSERT INTO "terms" VALUES(115,'apply',NULL,114,1,NULL,'b1d9b7f96afc660ccbe51a33976ad17e2bea740c97480948e23975855f1874c6',9,5);
INSERT INTO "terms" VALUES(116,'apply',NULL,114,3,NULL,'b9cc10b4166f3ce7d4d6c7acab97b18ec787db663ba6c4cecd3661264e810ec9',9,5);
INSERT INTO "terms" VALUES(117,'apply',NULL,115,3,NULL,'7b5c008509045fa19cd2603123f40e7e2e606bf19ba01d54b754f0dbf44b3208',11,6);
INSERT INTO "terms" VALUES(118,'apply',NULL,116,1,NULL,'9cf64392cade9c251211378643877d8899ded2c5eba89425a159972c1d52db5e',11,6);
INSERT INTO "terms" VALUES(119,'apply',NULL,1,52,NULL,'0c0b98b4d3324239c3293e745d1744fe43163b3a330f84eddfada6a76682826f',7,4);
INSERT INTO "terms" VALUES(120,'apply',NULL,119,1,NULL,'49269c67fccd7c6d2c3e75bfd1ab58a4cf5b89b76859ba90273d3bd6d1b26eb7',9,5);
INSERT INTO "terms" VALUES(121,'apply',NULL,119,3,NULL,'015e284013a1190b4bc7ffba20b86dde2513db4785519543a15e7120005f8f66',9,5);
INSERT INTO "terms" VALUES(122,'apply',NULL,120,3,NULL,'86d53e4dddc6390039fc37bc6304acb22fe6b11369ac6b0557599b5606896933',11,6);
INSERT INTO "terms" VALUES(123,'apply',NULL,121,1,NULL,'d6ef3d91e84b8d0457cd254fb37f16521eb130d2f7e56a1a48cc6fdbc8f287a6',11,6);
INSERT INTO "terms" VALUES(124,'apply',NULL,1,55,NULL,'0a7da06bedcf2a3554285222fa326d0f634b2574a05ac842de344ebb5a9699d9',7,4);
INSERT INTO "terms" VALUES(125,'apply',NULL,1,11,NULL,'01f2883e2fe9a8ccdcd575413fc5723299120de7c2e9683798b9bc5a08315293',7,4);
INSERT INTO "terms" VALUES(126,'apply',NULL,1,12,NULL,'1c1518e05edaff05d9d2540d01c9847fe0f75e752cc6d87d0e5f28a78e52b7d4',7,4);
INSERT INTO "terms" VALUES(127,'apply',NULL,1,56,NULL,'eae99315d7aebabb3eddb78b174010acaa80033bd473f8eba79df50c08e26aa6',7,4);
COMMIT;
