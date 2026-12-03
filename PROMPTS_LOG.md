# Log Dokumentasi Prompt AI — Eksperimen Modernisasi Hybrid Cloud (UAS ADSE)

**Mata Kuliah:** Rekayasa Perangkat Lunak Lanjut (ADSE) — Program Studi Teknik Informatika, UIN Syarif Hidayatullah Jakarta  
**Dosen Pengampu:** Rizal Broer (`RizalBroer@uinjkt.ac.id`)  
**Tim Penyusun:**
- Finia Naisyah Putri (`12409011010017`)
- Sohibur Rizki (`12409011030054`)
- Ramzi Fawaz Evan (`12409011010013`)

**Paper Acuan (Anchor Paper):** Praveen Kumar Koppanati (2025), *"AI-Driven Hybrid Strategies for Cloud Migration and Modernization of Java Applications"*, J. Artif. Intell. Mach. Learn. Data Sci., Vol. 3, Iss. 3, pp. 2848–2853, DOI: `10.51219/JAIMLD/Praveen-kumar/594`.  
**Repositori Proyek Kelompok (Baseline Monolith):** `https://github.com/Sohiburr/Spring-AI.git`

---

## Ringkasan Alur Interaksi & Prompt yang Digunakan

Seluruh proses replikasi eksperimen 6 fase, pembuatan dataset sintetis, eksekusi analisis kuantitatif, pembuatan grafik 300 DPI, hingga penyusunan naskah Paper IEEE Conference 2 kolom (`.docx`) dilakukan secara transparan dan bertahap melalui rangkaian prompt berikut:

### Prompt 1 — Perancangan Arsitektur Eksperimen 6 Fase & Implementasi Kode (Tahap 1)
- **Tujuan:** Memetakan 6 fase kerangka kerja Koppanati (2025) langsung ke arsitektur proyek UAS kelompok (`camunda-spring-boot-demo`), menulis seluruh kode eksperimen Python/YAML/Dockerfile/Java, mengeksekusinya secara deterministik (`random_state=42`), dan membangkitkan 4 grafik resolusi tinggi (300 DPI).
- **Prompt Pengguna (Ringkasan Verbatim):**
  > "Saya membutuhkan bantuanmu sebagai Senior Software Architect, Cloud Modernization Researcher, dan Academic Technical Writer untuk mengerjakan tugas UAS kelompok mata kuliah Rekayasa Perangkat Lunak Lanjut (ADSE) – Teknik Informatika, UIN Syarif Hidayatullah Jakarta. Saya melampirkan dua dokumen utama: (1) Paper Acuan Koppanati (2025) dan (2) Laporan Proyek UAS Kelompok (`camunda-spring-boot-demo`, Camunda 7 `Process_1xa8bbf`, Hibernate ORM + MySQL `db_order_ai`, Spring AI Groq LLM `openai/gpt-oss-20b`). Kerjakan secara bertahap: TAHAP 1 rancang arsitektur eksperimen lengkap yang menghubungkan kedua PDF tersebut, lalu tuliskan seluruh kode eksperimen yang siap dijalankan (Python untuk Fase 1, 2, 3, 4, 6 + generator grafik PNG resolusi tinggi; serta YAML/Dockerfile/Java refactoring untuk Fase 3 & 5) beserta tabel hasil angka eksperimennya."
- **Output & Verifikasi:**
  - Fase 1 (`01_discovery_assessment/discovery_analyzer.py`): Audit 21 komponen (skor kesiapan rata-rata 84,4/100; `OrderService` berisiko tinggi 45,5/100).
  - Fase 2 (`02_microservices_decomposition/build_graph_and_cluster.py`): Call graph 19 simpul / 28 sisi (`java_call_graph.gml`, `.json`), Spectral + KMeans ($k=3$) menghasilkan 3 microservices (Modularity $Q=0,5620$, Silhouette $0,8764$, kohesi terbobot $93,75\%$) + `fig1_dependency_clustering.png`.
  - Fase 3 (`03_hybrid_deployment/hybrid_placement_planner.py` + `kubernetes-hybrid-deployment.yaml`): Skor utilitas Hybrid 86,55 (+8,49% vs All-OnPrem, +13,43% vs All-Cloud) + `fig2_hybrid_tradeoffs.png`.
  - Fase 4 (`04_rl_autoscaling/rl_autoscaling_sim.py`): Q-Learning (1.800 episode) vs Rule-Based HPA (cold-start JVM 1 menit) menurunkan p95 latency 14,45% (156,23 ms -> 133,65 ms) dan pelanggaran SLA 90% (10 -> 1 menit) + `fig3_rl_vs_rule_autoscaling.png`.
  - Fase 5 (`05_devops_cicd_java/`): Multi-stage `Dockerfile` (`eclipse-temurin:17-jdk-alpine`), `ci-cd-pipeline.yaml`, `CatalogInventoryController.java`, dan `OrderBpmnServiceRefactored.java`.
  - Fase 6 (`06_aiops_anomaly/aiops_anomaly_detection.py`): 1.000 request sintetis (`endpoint_latency_logs.csv`, 75 anomali) dengan `IsolationForest(contamination=0.08)` menghasilkan Precision 93,75%, Recall 100%, F1-Score 96,77%, ROC-AUC 1,0000 + `fig4_aiops_anomaly_detection.png`.

### Prompt 2 — Verifikasi Struktur Direktori Proyek
- **Tujuan:** Memastikan struktur direktori proyek eksperimen rapi dan terorganisir sebelum melanjutkan ke penulisan paper.
- **Prompt Pengguna (Verbatim):**
  > "sebelum lanjut saya mau pastikan dulu, ini struktur foldernya gimana?"
- **Output:** Pohon struktur direktori lengkap `UAS_ADSE_Hybrid_Modernization_Kelompok/` mencakup folder `01`–`06`, `datasets/`, `figures/`, `paper/`, `PROMPTS_LOG.md`, `requirements.txt`, dan `README.md`.

### Prompt 3 — Pembuatan Skrip Otomatisasi Scaffolding Terminal & Prompt Antigravity
- **Tujuan:** Membuat skrip Python lintas platform (`setup_adse_project.py`) agar seluruh struktur folder, kode, dataset, dan grafik dapat dibangkitkan dan dijalankan langsung dari terminal lokal, sekaligus menyediakan prompt siap salin untuk Antigravity IDE.
- **Prompt Pengguna (Verbatim):**
  > "bisakah anda buat kodenya untuk saya paste di terminal agar bisa langsung membuat semua folder dan filenya. jika tidak bisa buatkan saya promptnya saja untuk antigravity"
- **Output:** Skrip `setup_adse_project.py` (terverifikasi membuat 27 file dan menjalankan seluruh 5 skrip Python tanpa galat), arsip awal `Tahap1_ADSE_Experiment_Assets.zip`, serta prompt terstruktur untuk Antigravity.

### Prompt 4 — Penyusunan Paper IEEE Conference 2 Kolom `.docx` (Tahap 2)
- **Tujuan:** Menulis naskah lengkap Paper IEEE Conference 2 kolom (5 halaman, <=15% teori, >=85% eksperimen, implementasi, hasil kuantitatif, dan pembahasan kritis) dalam format `.docx` siap unggah dengan seluruh grafik 300 DPI dan tabel tersemat rapi.
- **Prompt Pengguna (Verbatim):**
  > "oke lanjutkan ke tahap selanjutnya"
- **Output & Verifikasi Visual:**
  - File `paper/Paper_IEEE_ADSE_Hybrid_Modernization.docx` (Bahasa Inggris akademik standar IEEE Conference, 5 halaman utuh, Times New Roman 10pt, 3-author header block, 2 code listing, 5 fixed-width tables, 4 embedded 300-DPI figures, 7 IEEE references).
  - Diverifikasi secara visual melalui konversi PDF (LibreOffice headless) dan rasterisasi halaman (`pypdfium2`) untuk memastikan nol pemotongan tabel dan nol tumpang tindih antar-kolom.

### Prompt 5 — Finalisasi Submission, Log Prompt, ZIP Final, & Draft Email Dosen (Tahap 3)
- **Tujuan:** Menyusun rekap `PROMPTS_LOG.md`, mengemas seluruh aset akhir ke dalam satu arsip ZIP siap kirim, dan membuat draft email pengumpulan ke `RizalBroer@uinjkt.ac.id`.
- **Prompt Pengguna (Verbatim):**
  > "lanjutkan"
- **Output:** `PROMPTS_LOG.md`, arsip final `UAS_ADSE_Hybrid_Modernization_Kelompok.zip`, serta draft email pengumpulan resmi ke `RizalBroer@uinjkt.ac.id`.

---

## Catatan Reproduksibilitas
- Seluruh skrip eksperimen menggunakan *random seed* terkunci (`random_state=42`, `np.random.seed(42)`) sehingga angka pada tabel dan grafik dalam paper IEEE dapat direproduksi ulang 100% identik di mesin dosen maupun mahasiswa.
- Skrip Fase 2 dan Fase 6 menggunakan `networkx` dan `scikit-learn` (`KMeans`, `IsolationForest`) sebagai jalur utama, dilengkapi *fallback* NumPy/SciPy yang ekuivalen secara matematis apabila dijalankan pada lingkungan minimal tanpa instalasi paket eksternal.
