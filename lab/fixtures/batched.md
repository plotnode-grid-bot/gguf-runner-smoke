
llama_batched_bench: n_kv_max = 1024, n_batch = 2048, n_ubatch = 512, flash_attn = -1, is_pp_shared = 0, is_tg_separate = 0, n_gpu_layers = 0, n_threads = 2, n_threads_batch = 2

|    PP |     TG |    B |   N_KV |   T_PP s | S_PP t/s |   T_TG s | S_TG t/s |      T s |    S t/s |
|-------|--------|------|--------|----------|----------|----------|----------|----------|----------|
|    32 |     16 |    1 |     48 |    0.004 |  9060.02 |    0.010 |  1651.36 |    0.013 |  3630.59 |
|    32 |     16 |    2 |     96 |    0.004 | 17882.09 |    0.017 |  1901.59 |    0.020 |  4704.27 |

