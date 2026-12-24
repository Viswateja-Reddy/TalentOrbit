"""Generate rich, specific Phase 8.1 curriculum (`learning_topics.json` v2.0) and `roadmap_projects.json`.

Every skill receives specific, meaningful, non-repetitive learning units with concrete
objectives, practical exercises, expected deliverables, and completion criteria.
"""

import json
from pathlib import Path

KB_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "knowledge_base"

# Hand-crafted specific subtopics for major skills (title, activity_type, difficulty, minutes, exercise, deliverable)
CURATED_UNITS: dict[str, list[tuple[str, str, str, int, str, str]]] = {
    "Python": [
        ("Python variables, primitive types and input/output", "learn", "beginner", 45, "Write a script reading user input, validating numeric types, and printing formatted summaries.", "Working CLI script with type conversions"),
        ("Conditional statements and iteration patterns", "learn", "beginner", 60, "Implement grade classification and menu-driven loops with break/continue guards.", "Control-flow practice script"),
        ("Lists, tuples, dictionaries and sets", "practice", "beginner", 75, "Build an in-memory inventory lookup using dicts and deduplicate tags with sets.", "Collections utility module"),
        ("Functions, default parameters and scope", "learn", "beginner", 60, "Refactor repeated logic into pure, type-annotated functions with docstrings.", "Reusable helper functions file"),
        ("List/dict comprehensions and generator expressions", "practice", "intermediate", 60, "Transform a list of records using comprehensions and stream large lines via generators.", "Benchmarked transformation script"),
        ("Exception handling and defensive validation", "practice", "intermediate", 60, "Wrap parsing and division logic in targeted try/except/else/finally blocks with custom errors.", "Safe parser with clear error messages"),
        ("File handling, CSV and JSON serialization", "implement", "intermediate", 75, "Read a CSV dataset, aggregate totals, and write a clean UTF-8 JSON summary report.", "JSON report generated from CSV"),
        ("Modules, packages and virtual environments", "learn", "intermediate", 45, "Structure a two-module Python package inside a clean .venv and pin requirements.", "Organized package directory"),
        ("Object-oriented Python: classes and dunder methods", "implement", "intermediate", 90, "Model a small library system with classes, encapsulation, and __repr__/__eq__.", "OOP module with sample driver"),
        ("HTTP requests and external API consumption", "implement", "intermediate", 60, "Query a public JSON API with timeouts, status checks, and structured error handling.", "API client script"),
        ("Unit testing with pytest and fixtures", "practice", "intermediate", 75, "Write parameterized pytest tests covering happy paths and edge cases for your helper module.", "Passing pytest test suite"),
        ("Practical Python data-processing mini-utility", "implement", "intermediate", 90, "Combine file parsing, validation, aggregation, and tests into one CLI utility.", "Tested CLI data utility"),
    ],
    "JavaScript": [
        ("Variables (let/const), types and lexical scope", "learn", "beginner", 45, "Compare var/let/const hoisting and block scope with small runnable snippets.", "Scope reference script"),
        ("Arrays, objects and ES6 destructuring", "practice", "beginner", 60, "Use map, filter, reduce, and spread syntax to summarize a product catalog array.", "Array transformation exercises"),
        ("Functions, arrow syntax and closures", "learn", "intermediate", 75, "Build a counter factory and memoized helper demonstrating closure state retention.", "Closure examples module"),
        ("DOM selection, manipulation and rendering", "implement", "beginner", 60, "Dynamically render a filterable list of cards into the DOM from a JS array.", "Interactive list snippet"),
        ("Browser event handling and delegation", "practice", "intermediate", 60, "Handle click/input/submit events with preventDefault and parent event delegation.", "Form & list event handler"),
        ("Promises and asynchronous control flow", "learn", "intermediate", 60, "Chain Promise operations and handle rejections cleanly with Promise.all and catch.", "Async promise demo"),
        ("Async/await and structured error handling", "practice", "intermediate", 60, "Convert a nested promise chain to async/await with try/catch error states.", "Clean async loader function"),
        ("Fetch API and REST integration", "implement", "intermediate", 75, "Fetch JSON from a REST endpoint, handle non-2xx statuses, and display loading/error UI.", "Working fetch wrapper"),
        ("ES modules and code organization", "learn", "intermediate", 45, "Split helpers, API calls, and UI rendering into clean import/export modules.", "Modular JS structure"),
        ("Interactive vanilla JS mini-application", "implement", "intermediate", 90, "Build a responsive client-side note or expense tracker with localStorage persistence.", "Working browser mini-app"),
    ],
    "React.js": [
        ("JSX syntax and functional component structure", "learn", "beginner", 45, "Compose a clean page header, card, and footer from small functional components.", "Component hierarchy"),
        ("Props, children and reusable UI patterns", "practice", "beginner", 60, "Create a reusable Badge and Button component supporting variant and size props.", "Reusable UI components"),
        ("State management with useState", "implement", "beginner", 60, "Build an interactive filter bar and counter updating UI state immutably.", "Stateful interactive widget"),
        ("Event handlers and controlled forms", "implement", "intermediate", 75, "Implement a registration form with controlled inputs and inline validation messages.", "Validated form component"),
        ("Conditional rendering, lists and stable keys", "practice", "beginner", 45, "Render dynamic task lists with empty states and stable ID keys (no index keys).", "Dynamic list component"),
        ("Side effects and cleanup with useEffect", "learn", "intermediate", 75, "Fetch data on mount, handle abort/cleanup, and manage dependency arrays properly.", "Async data-fetching hook"),
        ("Client-side routing with React Router", "implement", "intermediate", 75, "Configure nested routes, navigation links, active states, and a 404 fallback page.", "Multi-page React router"),
        ("Shared state with React Context", "implement", "intermediate", 75, "Create a light/dark theme provider or auth context consumed across sibling components.", "Context provider & hook"),
        ("Performance basics: memo, useMemo and useCallback", "learn", "intermediate", 60, "Profile a filtered list and avoid unnecessary child re-renders on unrelated state changes.", "Optimized list component"),
        ("Component testing with Vitest and Testing Library", "practice", "intermediate", 75, "Write tests verifying rendering, user clicks, form errors, and mocked API states.", "Passing Vitest suite"),
        ("Build a responsive React dashboard slice", "implement", "intermediate", 90, "Combine layout, reusable cards, filters, and API states into a polished responsive view.", "Responsive dashboard page"),
    ],
    "SQL": [
        ("Relational modeling, primary and foreign keys", "learn", "beginner", 60, "Design normalized tables for users, orders, and products with PK/FK constraints.", "Normalized ER schema"),
        ("DDL table creation and constraints", "implement", "beginner", 45, "Write CREATE TABLE statements with NOT NULL, UNIQUE, CHECK, and DEFAULT rules.", "SQL schema script"),
        ("SELECT projections, WHERE filtering and ORDER BY", "practice", "beginner", 60, "Filter records using AND/OR, IN, BETWEEN, LIKE, and NULL checks.", "Query practice sheet"),
        ("Aggregate functions, GROUP BY and HAVING", "practice", "beginner", 60, "Compute monthly totals, averages, and filter grouped results with HAVING.", "Aggregation query set"),
        ("INNER JOIN across related tables", "practice", "intermediate", 60, "Join customers, orders, and line items to list completed purchases cleanly.", "INNER JOIN query report"),
        ("LEFT JOIN and finding missing records", "practice", "intermediate", 60, "Identify customers with zero orders and handle NULLs using COALESCE.", "LEFT JOIN diagnostics"),
        ("Subqueries and correlated queries", "practice", "intermediate", 75, "Find above-average products per category using scalar and correlated subqueries.", "Subquery solutions"),
        ("Common Table Expressions (CTEs)", "implement", "intermediate", 75, "Rewrite a deeply nested query into readable chained WITH clauses.", "Modular CTE report"),
        ("Window functions: ROW_NUMBER, RANK, DENSE_RANK", "practice", "intermediate", 90, "Rank top performers per department and compute running totals with OVER().", "Analytics window queries"),
        ("Indexes and B-Tree lookup mechanics", "learn", "intermediate", 60, "Add an index on a filtered foreign key and explain read vs write trade-offs.", "Indexing comparison note"),
        ("Transactions, ACID and isolation levels", "learn", "intermediate", 60, "Trace a bank transfer transaction using BEGIN, COMMIT, and ROLLBACK.", "Transactional SQL flow"),
        ("Reading EXPLAIN query execution plans", "practice", "advanced", 75, "Compare sequential scan vs index scan cost on a seeded table.", "EXPLAIN plan summary"),
        ("Practical business analytics SQL case study", "implement", "intermediate", 90, "Answer 6 realistic retention/revenue questions against a sample multi-table schema.", "Analytics SQL notebook"),
    ],
    "FastAPI": [
        ("FastAPI app structure and router modularity", "learn", "beginner", 45, "Organize main.py, routers, schemas, and services into clean modules.", "Modular starter app"),
        ("Path, query and body parameter handling", "practice", "beginner", 60, "Build GET/POST endpoints validating pagination limits and optional search filters.", "Parameterized endpoints"),
        ("Pydantic v2 request and response schemas", "implement", "intermediate", 75, "Define strict input/output DTOs excluding internal fields and validating ranges.", "Typed Pydantic schemas"),
        ("Dependency injection and reusable guards", "learn", "intermediate", 60, "Inject a database session and authenticated user dependency into route handlers.", "Clean Depends() wiring"),
        ("Async SQLAlchemy CRUD persistence", "implement", "intermediate", 90, "Implement async create, read, update, and delete endpoints with proper transactions.", "Persistent CRUD router"),
        ("Authentication fundamentals and JWT protection", "implement", "intermediate", 90, "Protect routes using Bearer token verification and enforce resource ownership.", "Protected API endpoint"),
        ("Structured error handling and status codes", "practice", "intermediate", 60, "Return consistent 400/401/403/404/422 JSON error envelopes without stack traces.", "Exception handlers"),
        ("Automated API testing with pytest and HTTPX", "practice", "intermediate", 75, "Write async integration tests covering valid payloads, 401 auth, and 422 validation.", "Passing API test file"),
        ("OpenAPI/Swagger documentation polish", "practice", "beginner", 45, "Add tags, summaries, response models, and verify /docs accurately reflects the API.", "Documented OpenAPI spec"),
        ("Build a complete mini CRUD backend service", "implement", "intermediate", 90, "Combine validation, persistence, auth, tests, and docs into one runnable service.", "Runnable FastAPI service"),
    ],
    "Machine Learning": [
        ("Supervised, unsupervised and reinforcement learning", "learn", "beginner", 45, "Classify 10 real-world problems by learning paradigm and target variable type.", "ML problem taxonomy"),
        ("Data preprocessing and train/test splitting", "practice", "beginner", 60, "Split a dataset cleanly without leakage and check class balance.", "Leak-free split notebook"),
        ("Linear regression and loss minimization", "implement", "beginner", 75, "Fit a linear model, inspect coefficients, and plot predicted vs actual residuals.", "Regression baseline"),
        ("Logistic regression for binary classification", "implement", "intermediate", 75, "Train a logistic classifier and inspect sigmoid probability thresholds.", "Binary classifier"),
        ("Decision trees and split criteria", "learn", "intermediate", 60, "Compare Gini vs entropy trees across varying max_depth values.", "Tree depth comparison"),
        ("Random forests and ensemble variance reduction", "implement", "intermediate", 75, "Compare a single tree against a RandomForestClassifier on validation score.", "Ensemble comparison"),
        ("Clustering fundamentals with K-Means", "practice", "intermediate", 60, "Group unlabeled points with K-Means and choose k using the elbow method.", "Clustering notebook"),
        ("Overfitting, underfitting and bias-variance", "learn", "intermediate", 60, "Plot train vs validation learning curves to diagnose high bias vs high variance.", "Diagnostic curves"),
        ("Cross-validation strategies (k-fold & stratified)", "practice", "intermediate", 60, "Run 5-fold stratified CV and report mean ± standard deviation.", "CV evaluation table"),
        ("Classification metrics: precision, recall, F1, ROC", "practice", "intermediate", 75, "Analyze an imbalanced confusion matrix and compare F1 vs accuracy.", "Metrics analysis report"),
        ("Regression metrics: MAE, RMSE and R²", "practice", "intermediate", 45, "Evaluate sensitivity to outliers across MAE and RMSE on test predictions.", "Error metrics summary"),
        ("Hyperparameter tuning with Grid/Random Search", "implement", "intermediate", 75, "Tune regularization and tree depth strictly on training CV folds.", "Tuned pipeline"),
        ("End-to-end scikit-learn ML experiment", "implement", "intermediate", 105, "Compare 3 models cleanly in one reproducible Pipeline and document trade-offs.", "ML experiment report"),
    ],
    "Feature Engineering": [
        ("Numerical, categorical, ordinal and datetime types", "learn", "beginner", 45, "Audit column dtypes in a real CSV and classify encoding needs per feature.", "Data dictionary table"),
        ("Missing value diagnostics and imputation", "practice", "beginner", 60, "Compare median/mode imputation and missing-indicator flags inside a split.", "Imputation experiment"),
        ("One-hot, ordinal and target encoding", "implement", "intermediate", 75, "Apply OneHotEncoder with handle_unknown='ignore' and inspect expanded columns.", "Encoded feature matrix"),
        ("Feature scaling: StandardScaler vs MinMaxScaler", "practice", "intermediate", 60, "Compare KNN/logistic accuracy with and without scaling on mixed-unit columns.", "Scaling benchmark"),
        ("Skewness and non-linear feature transformations", "practice", "intermediate", 60, "Apply log1p/power transforms to skewed income features and inspect histograms.", "Transformed distributions"),
        ("Outlier detection with IQR and z-scores", "practice", "intermediate", 60, "Flag extreme points and compare clipping vs retaining valid rare events.", "Outlier audit note"),
        ("Domain-driven feature creation and ratios", "implement", "intermediate", 75, "Create interaction, ratio, and calendar features from raw transaction timestamps.", "Engineered feature set"),
        ("Feature selection and collinearity checks", "practice", "intermediate", 75, "Drop constant/high-correlation features and inspect mutual information rankings.", "Selected feature list"),
        ("Preventing data leakage in ML pipelines", "learn", "intermediate", 60, "Wrap scalers, imputers, and encoders inside sklearn ColumnTransformer + Pipeline.", "Leak-safe Pipeline"),
        ("Before-and-after feature engineering benchmark", "implement", "intermediate", 90, "Measure cross-validated lift comparing raw baseline vs engineered pipeline.", "Feature lift summary"),
    ],
    "Linear Algebra": [
        ("Scalars, vectors and geometric intuition", "learn", "beginner", 45, "Represent feature rows as vectors and plot 2D arrows with NumPy/Matplotlib.", "Vector visual notebook"),
        ("Vector addition, scaling and linear combinations", "practice", "beginner", 45, "Compute weighted sums of vectors manually and verify with NumPy.", "Linear combo checks"),
        ("Dot products and cosine similarity", "implement", "beginner", 60, "Implement cosine similarity from scratch and test on semantic toy vectors.", "Cosine similarity helper"),
        ("Vector norms (L1, L2) and unit normalization", "practice", "beginner", 45, "Normalize vectors to unit length and confirm L2 norm equals 1.0.", "Normalization exercises"),
        ("Matrices, transpose and shape alignment", "learn", "beginner", 60, "Verify transpose identities and practice broadcasting rules in NumPy.", "Matrix basics notebook"),
        ("Matrix multiplication as linear transformation", "practice", "intermediate", 75, "Multiply input batches by weight matrices and inspect output shapes.", "Transformation demo"),
        ("Determinants, inverse and matrix rank", "learn", "intermediate", 60, "Check invertibility and linear dependence on singular vs full-rank matrices.", "Rank analysis script"),
        ("Linear independence and basis intuition", "learn", "intermediate", 45, "Explain how collinear features reduce effective matrix rank.", "Conceptual summary"),
        ("Eigenvalues, eigenvectors and PCA intuition", "practice", "advanced", 75, "Compute np.linalg.eig on a covariance matrix and interpret principal directions.", "Eigen/PCA notebook"),
        ("Applying linear algebra to ML embeddings", "implement", "intermediate", 75, "Run batched similarity search across normalized matrix rows using matrix multiply.", "Vector search snippet"),
    ],
    "Matplotlib": [
        ("Figure and Axes object-oriented API", "learn", "beginner", 45, "Create figures using plt.subplots() and style axes titles cleanly.", "Reusable plot template"),
        ("Line charts and time-series trends", "practice", "beginner", 45, "Plot training loss curves across epochs with markers and gridlines.", "Loss curve plot"),
        ("Scatter plots and multivariate relationships", "practice", "beginner", 45, "Visualize two numeric features colored by class label with alpha blending.", "Feature scatter plot"),
        ("Bar charts and categorical comparisons", "practice", "beginner", 45, "Build sorted horizontal bar charts with value annotations.", "Model comparison bar plot"),
        ("Histograms and distribution checks", "practice", "beginner", 60, "Compare bin counts and inspect skewness across numeric dataset columns.", "Distribution grid"),
        ("Subplots, legends and publication formatting", "implement", "intermediate", 60, "Arrange a 2x2 diagnostic grid with shared legends, tight_layout, and high-DPI save.", "Multi-panel figure"),
        ("Confusion matrix and ROC visualizations", "implement", "intermediate", 60, "Plot a labeled heatmap confusion matrix and multi-model ROC curves.", "Classifier diagnostics"),
        ("Exploratory data analysis visual report", "implement", "intermediate", 75, "Produce 4 clear, honestly labeled charts answering questions on a real dataset.", "EDA visual notebook"),
    ],
    "Retrieval-Augmented Generation": [
        ("Why RAG reduces LLM hallucinations", "learn", "beginner", 45, "Compare parametric LLM memory against grounded external context retrieval.", "RAG architecture note"),
        ("Document ingestion, cleaning and metadata", "implement", "beginner", 60, "Clean raw text and attach stable source IDs, titles, and verification statuses.", "Document preprocessor"),
        ("Token-aware chunking and overlap trade-offs", "implement", "intermediate", 75, "Split long documents by token budget with overlap and inspect boundary context.", "Chunking experiment"),
        ("Dense embeddings and cosine similarity", "practice", "intermediate", 60, "Generate normalized embeddings and compare similar vs unrelated query scores.", "Embedding probe script"),
        ("Vector database collections and payload filters", "implement", "intermediate", 75, "Index vectors into Qdrant with metadata filters and verify persistence.", "Qdrant collection demo"),
        ("Hybrid retrieval: semantic + BM25 RRF fusion", "implement", "intermediate", 90, "Fuse vector ranks and exact keyword ranks using Reciprocal Rank Fusion.", "Hybrid ranker snippet"),
        ("Context assembly under token budgets", "practice", "intermediate", 60, "Format retrieved passages as [S1]..[SN] reference blocks safely.", "Context builder"),
        ("Grounded prompting and prompt-injection defense", "learn", "intermediate", 60, "Instruct the model to treat retrieved text as passive data only.", "Hardened prompt"),
        ("Strict citation validation and fallback states", "implement", "intermediate", 75, "Strip fabricated citation IDs and return insufficient_context when scores are low.", "Citation validator"),
        ("Retrieval evaluation: Hit Rate@K and MRR", "practice", "advanced", 90, "Evaluate a labeled query set comparing semantic-only vs hybrid retrieval.", "Benchmark report"),
        ("Build a mini document Q&A prototype", "implement", "intermediate", 105, "Wire ingestion, retrieval, grounded generation, and citations end to end.", "Working RAG prototype"),
    ],
    "Large Language Models": [
        ("Transformer architecture and self-attention overview", "learn", "intermediate", 60, "Trace how query/key/value attention weights context across tokens.", "Attention summary"),
        ("Tokenization, context windows and token limits", "practice", "beginner", 45, "Inspect token counts for code vs prose and estimate prompt budgets.", "Token budget notes"),
        ("Decoding parameters: temperature and top-p", "practice", "beginner", 45, "Compare deterministic extraction (temp=0.1) vs creative outputs.", "Param comparison"),
        ("Structured JSON outputs and schema validation", "implement", "intermediate", 75, "Enforce Pydantic-validated JSON Schema outputs with bounded retry logic.", "Structured LLM wrapper"),
        ("Latency, rate limits and resilient error handling", "practice", "intermediate", 60, "Handle 429, timeout, and empty-response errors cleanly with correlation IDs.", "Resilient client pattern"),
        ("RAG vs fine-tuning decision framework", "learn", "intermediate", 45, "Evaluate cost, freshness, citations, and accuracy across 4 realistic scenarios.", "Architecture trade-offs"),
        ("Safety, PII minimization and prompt hygiene", "learn", "intermediate", 60, "Redact sensitive fields and avoid logging raw prompts or provider secrets.", "Safety checklist"),
        ("Build a typed extraction LLM utility", "implement", "intermediate", 90, "Parse unstructured notes into validated Pydantic objects using Groq/OpenAI SDK.", "Working extractor"),
    ],
    "Generative AI": [
        ("Generative AI landscape and practical use cases", "learn", "beginner", 45, "Categorize text, code, extraction, and retrieval workflows by risk level.", "Use-case matrix"),
        ("Prompt design patterns: zero-shot and few-shot", "practice", "beginner", 60, "Compare zero-shot vs few-shot extraction accuracy on 5 sample inputs.", "Prompt experiment"),
        ("Hallucination detection and grounding patterns", "learn", "intermediate", 60, "Identify unsupported claims and apply evidence-only generation guards.", "Grounding checklist"),
        ("Evaluating generative output quality", "practice", "intermediate", 60, "Build a small rubric checking relevance, completeness, format, and safety.", "Eval rubric"),
        ("User consent, privacy and UX transparency", "learn", "intermediate", 45, "Design clear disclosure states for AI-assisted features and failure recovery.", "UX disclosure pattern"),
        ("Practical GenAI feature integration", "implement", "intermediate", 90, "Ship a single reliable, schema-validated AI endpoint with safe fallback.", "Integrated endpoint"),
    ],
    "Prompt Engineering": [
        ("System vs user instructions and role clarity", "learn", "beginner", 45, "Separate durable policy rules from dynamic user inputs.", "Prompt template"),
        ("Clear constraints, delimiters and output format", "practice", "beginner", 45, "Use explicit delimiters around untrusted input text and request JSON.", "Delimited prompt"),
        ("Few-shot examples and edge-case steering", "practice", "intermediate", 60, "Add concise positive and boundary examples to stabilize output structure.", "Few-shot template"),
        ("Prompt injection defenses and validation", "learn", "intermediate", 60, "Test adversarial embedded instructions and verify schema guards reject them.", "Injection test note"),
        ("Iterative prompt versioning and regression checks", "practice", "intermediate", 60, "Version prompts explicitly and compare outputs across a fixed sample set.", "Prompt changelog"),
    ],
    "Embeddings": [
        ("What dense vector embeddings represent", "learn", "beginner", 45, "Contrast sparse keyword bags with dense semantic vectors.", "Concept summary"),
        ("Dot product, Euclidean and cosine similarity", "practice", "beginner", 45, "Verify normalized vectors yield identical dot product and cosine scores.", "Similarity script"),
        ("Query vs document instruction formatting", "learn", "intermediate", 45, "Test BGE retrieval query instruction prefixing on sample searches.", "Instruction test"),
        ("Batch encoding and CPU optimization", "practice", "intermediate", 60, "Encode passages in batches off the async event loop and measure timing.", "Batch encoder benchmark"),
        ("Vector-space compatibility and fingerprinting", "learn", "intermediate", 45, "Explain why 384-dim MiniLM and BGE vectors cannot share one collection.", "Fingerprint design note"),
    ],
    "Vector Databases": [
        ("Exact vs Approximate Nearest Neighbor (HNSW)", "learn", "intermediate", 60, "Compare brute-force search cost with HNSW recall/latency trade-offs.", "ANN summary"),
        ("Collections, distance metrics and vector params", "implement", "beginner", 60, "Create a Qdrant cosine collection matching embedding dimensionality.", "Collection setup script"),
        ("Metadata payloads and filtered vector search", "implement", "intermediate", 60, "Attach structured payloads and execute filtered semantic queries.", "Filtered search demo"),
        ("Deterministic point IDs and idempotent upserts", "practice", "intermediate", 45, "Use UUID5 IDs derived from content hashes to prevent duplicate vectors.", "Upsert helper"),
        ("Persistence, backups and storage locks", "learn", "intermediate", 45, "Manage clean shutdown and single-process locks in embedded Qdrant.", "Lifecycle checklist"),
    ],
    "Natural Language Processing": [
        ("Text cleaning, Unicode normalization and noise", "practice", "beginner", 45, "Normalize whitespace, casing, and symbols while preserving C++/C# tokens.", "Text cleaner utility"),
        ("Subword tokenization fundamentals", "learn", "intermediate", 45, "Inspect how BPE/WordPiece splits rare words and code identifiers.", "Token inspection notes"),
        ("TF-IDF and BM25 lexical matching", "implement", "intermediate", 75, "Score documents using BM25 and compare against semantic similarity.", "BM25 ranking snippet"),
        ("Named entity and structured information extraction", "practice", "intermediate", 60, "Extract canonical skills and entities from short sample paragraphs.", "Extraction demo"),
        ("Text classification baseline workflow", "implement", "intermediate", 75, "Train a TF-IDF + LogisticRegression baseline and inspect error cases.", "NLP baseline notebook"),
        ("Transformer-based NLP pipelines", "practice", "intermediate", 60, "Run a lightweight pretrained sentiment or embedding model locally.", "Pipeline demo"),
    ],
    "Hugging Face": [
        ("Hub models, model cards and licensing checks", "learn", "beginner", 45, "Verify task, dimension, size, and license before adopting a model.", "Model review checklist"),
        ("Local caching and offline inference setup", "practice", "intermediate", 45, "Confirm cached weights load cleanly offline without re-downloading.", "Offline check script"),
        ("Using SentenceTransformers for retrieval", "implement", "intermediate", 60, "Load BAAI/bge-small-en-v1.5 lazily behind a thread lock on CPU.", "Reusable embedder"),
        ("Tokenizers and sequence length management", "practice", "intermediate", 60, "Count exact subword tokens to avoid silent truncation.", "Token counter helper"),
        ("Comparing candidate pretrained models", "practice", "intermediate", 60, "Benchmark load time, memory footprint, and latency across two models.", "Model comparison note"),
    ],
    "Model Evaluation": [
        ("Train/validation/test separation discipline", "learn", "beginner", 45, "Explain why test sets must remain untouched during tuning.", "Evaluation protocol"),
        ("Confusion matrix and error taxonomy", "practice", "beginner", 60, "Inspect false positives and false negatives qualitatively.", "Error analysis table"),
        ("Precision, recall, F1 and PR curves", "practice", "intermediate", 60, "Choose decision thresholds matching asymmetric business costs.", "Threshold plot"),
        ("Calibration, held-out splits and drift awareness", "learn", "intermediate", 60, "Split calibration vs held-out evaluation sets to prevent overfitting metrics.", "Eval split design"),
        ("Reproducible evaluation script design", "implement", "intermediate", 75, "Automate metric reporting into structured JSON for repeatable comparisons.", "CLI eval script"),
    ],
    "Docker": [
        ("Images vs containers and OS-level isolation", "learn", "beginner", 45, "Contrast container namespaces/cgroups with full virtual machines.", "Architecture diagram"),
        ("Writing clean Dockerfiles and .dockerignore", "implement", "beginner", 60, "Containerize a Python or Node service with layer caching and non-root user.", "Working Dockerfile"),
        ("Multi-stage builds for smaller images", "implement", "intermediate", 60, "Shrink image size by separating build dependencies from runtime image.", "Before/after size check"),
        ("Volumes, networks and environment config", "practice", "intermediate", 60, "Run backend + DB containers connected on a bridge network with env files.", "Container networking"),
        ("Docker Compose multi-service orchestration", "implement", "intermediate", 75, "Compose frontend, API, and Postgres with healthchecks.", "docker-compose.yml"),
        ("Container debugging and log inspection", "practice", "intermediate", 45, "Inspect failing containers with docker logs, exec, and health status.", "Debug cheatsheet"),
    ],
    "Embedded C": [
        ("Pointers, memory layout and const correctness", "learn", "beginner", 60, "Trace stack, static, and flash placement of embedded variables.", "Memory map notes"),
        ("Bitwise operations and hardware register masks", "practice", "beginner", 60, "Write macros to set, clear, toggle, and test individual register bits.", "Bitmask utility header"),
        ("The volatile keyword and memory-mapped I/O", "learn", "intermediate", 60, "Explain why compiler optimizations break polling without volatile.", "MMIO register example"),
        ("Fixed-width integer types (stdint.h) and endianness", "practice", "beginner", 45, "Pack/unpack big-endian protocol bytes safely without undefined behavior.", "Protocol serializer"),
        ("Interrupt-safe flags and ring buffers", "implement", "intermediate", 75, "Implement a fixed-size circular buffer with zero heap allocation.", "Static ring buffer"),
        ("Linker scripts, startup code and debugging", "learn", "advanced", 75, "Trace reset vector → .data/.bss init → main() lifecycle.", "Boot sequence notes"),
    ],
    "MQTT": [
        ("Publish-subscribe architecture and brokers", "learn", "beginner", 45, "Map publishers, topics, brokers, and subscribers for sensor telemetry.", "Telemetry diagram"),
        ("Hierarchical topic design and wildcards", "practice", "beginner", 45, "Design device/site/sensor topics and test + and # wildcard subscriptions.", "Topic taxonomy"),
        ("QoS levels 0, 1, 2 and retained messages", "learn", "intermediate", 60, "Compare reliability, latency, and bandwidth trade-offs per QoS.", "QoS decision matrix"),
        ("Last Will and Testament (LWT) for offline alerts", "practice", "intermediate", 45, "Simulate an abrupt disconnect and verify broker publishes offline status.", "LWT test script"),
        ("Simulated Python/ESP32 telemetry publisher", "implement", "intermediate", 75, "Publish JSON temperature readings periodically to a local broker.", "Working publisher"),
        ("Securing MQTT with TLS and per-device creds", "learn", "intermediate", 60, "Replace anonymous broker access with TLS and unique device ACLs.", "Security checklist"),
    ],
}


def build_generic_specific_units(skill_name: str, sid: str, cat: str, rids: list[str], prereq_ids: list[str]) -> list[dict]:
    """Generate 5 distinct, specific, actionable units for skills without a custom list above."""
    templates = [
        (
            f"{skill_name} architecture, terminology and core mental model",
            "learn",
            "beginner",
            60,
            f"Map the core components, vocabulary, and typical real-world use cases of {skill_name}.",
            f"One-page concept map summarizing {skill_name} fundamentals",
        ),
        (
            f"{skill_name} setup and foundational hands-on exercises",
            "practice",
            "beginner",
            75,
            f"Set up a clean sandbox for {skill_name} and execute 3–4 focused foundational examples.",
            f"Working starter examples demonstrating core {skill_name} workflows",
        ),
        (
            f"{skill_name} intermediate patterns, best practices and pitfalls",
            "learn",
            "intermediate",
            75,
            f"Study common idioms, edge cases, and error modes encountered with {skill_name}.",
            f"Troubleshooting and best-practice checklist for {skill_name}",
        ),
        (
            f"{skill_name} applied implementation exercise",
            "implement",
            "intermediate",
            90,
            f"Build a small, self-contained feature or script solving a realistic problem with {skill_name}.",
            f"Tested mini-implementation showcasing {skill_name}",
        ),
        (
            f"{skill_name} debugging, optimization and review",
            "practice",
            "intermediate",
            60,
            f"Review your implementation for clarity, edge cases, performance, and document key trade-offs.",
            f"Refactored example with concise technical notes",
        ),
    ]
    out = []
    prev_id = None
    for idx, (title, atype, diff, mins, exercise, deliverable) in enumerate(templates, start=1):
        tid = f"topic-{sid}-{idx:02d}"
        deps = list(prereq_ids) if idx == 1 else ([prev_id] if prev_id else [])
        out.append({
            "topic_id": tid,
            "skill_id": sid,
            "skill_name": skill_name,
            "category": cat,
            "role_ids": rids,
            "title": title,
            "description": f"Focused study unit in {skill_name}: {title}.",
            "learning_objective": f"Demonstrate practical understanding of '{title}'.",
            "practical_exercise": exercise,
            "expected_output": deliverable,
            "completion_criteria": f"Completed: {deliverable}.",
            "difficulty": diff,
            "prerequisite_topic_ids": deps,
            "estimated_minutes": mins,
            "activity_type": atype,
            "dataset_version": "2.0",
        })
        prev_id = tid
    return out


def build_projects(roles: list[dict]) -> list[dict]:
    projects_by_role = {
        "Software Development Engineer": [
            ("Modular CLI Issue Tracker", ["Python", "Data Structures and Algorithms", "Git", "Unit Testing"]),
            ("Algorithm Visualizer & Benchmark Tool", ["Data Structures and Algorithms", "Python", "Object-Oriented Programming"]),
        ],
        "Full Stack Developer": [
            ("Full-Stack Expense & Budget Tracker", ["React.js", "Node.js", "REST APIs", "PostgreSQL", "JWT"]),
            ("Team Task & Kanban Board", ["React.js", "Express.js", "MongoDB", "HTML", "CSS"]),
        ],
        "Frontend Developer": [
            ("Responsive Analytics Dashboard", ["React.js", "JavaScript", "Tailwind CSS", "REST APIs"]),
            ("Accessible Product Catalog & Filter App", ["HTML", "CSS", "JavaScript", "React.js", "Unit Testing"]),
        ],
        "Backend Developer": [
            ("Authenticated Task Management REST API", ["Python", "REST APIs", "PostgreSQL", "JWT", "Docker"]),
            ("Rate-Limited URL Shortener Service", ["REST APIs", "Database Design", "Redis", "API Testing"]),
        ],
        "Python Developer": [
            ("Automated CSV-to-Report Pipeline", ["Python", "SQL", "Unit Testing", "Git"]),
            ("Async FastAPI Bookmark Manager", ["Python", "FastAPI", "PostgreSQL", "Docker"]),
        ],
        "Java Developer": [
            ("Spring Boot Inventory Ledger API", ["Java", "Spring Boot", "MySQL", "REST APIs"]),
            ("Modular Employee Payroll Service", ["Java", "Object-Oriented Programming", "SQL", "Unit Testing"]),
        ],
        "Data Analyst": [
            ("Retail Sales KPI Dashboard", ["SQL", "Excel", "Data Cleaning", "Power BI"]),
            ("Customer Churn Exploratory Report", ["Python", "Pandas", "Data Visualization", "Statistics"]),
        ],
        "Data Scientist": [
            ("House Price Regression & Feature Study", ["Python", "Pandas", "Scikit-learn", "Feature Engineering"]),
            ("Customer Segmentation Clustering Project", ["NumPy", "Pandas", "Statistics", "Machine Learning"]),
        ],
        "Machine Learning Engineer": [
            ("End-to-End Imbalanced Classification Pipeline", ["Python", "Machine Learning", "Scikit-learn", "Model Evaluation"]),
            ("PyTorch Image Classifier Inference API", ["PyTorch", "Deep Learning", "FastAPI", "Docker"]),
        ],
        "AI Engineer": [
            ("Grounded Document Q&A RAG System", ["Python", "Retrieval-Augmented Generation", "Embeddings", "Vector Databases", "FastAPI"]),
            ("Structured Resume/Note Extraction Service", ["Large Language Models", "Prompt Engineering", "FastAPI", "Model Evaluation"]),
        ],
        "DevOps Engineer": [
            ("Dockerized Multi-Service CI/CD Pipeline", ["Docker", "CI/CD", "GitHub", "Linux"]),
            ("Infrastructure-as-Code Staging Environment", ["Terraform", "Infrastructure as Code", "Linux", "Monitoring and Logging"]),
        ],
        "Cloud Engineer": [
            ("Three-Tier Cloud Web Architecture Plan", ["AWS", "Computer Networks", "Linux", "Network Security"]),
            ("Containerized Serverless API Deployment", ["Docker", "Kubernetes", "Infrastructure as Code", "Azure"]),
        ],
        "Cybersecurity Analyst": [
            ("Defensive Log Anomaly & Alert Script", ["Linux", "Python", "SIEM", "Cybersecurity Fundamentals"]),
            ("OWASP Top-10 Web Hardening Audit", ["Web Security", "HTTP", "Network Security", "Cryptography"]),
        ],
        "Embedded Software Engineer": [
            ("Simulated Microcontroller Sensor Driver", ["Embedded C", "Microcontrollers", "UART", "I2C"]),
            ("RTOS Multi-Task Telemetry Firmware Design", ["RTOS", "C", "ARM Architecture", "Firmware Development"]),
        ],
        "IoT Developer": [
            ("Simulated MQTT Environmental Telemetry Hub", ["MQTT", "Python", "Sensor Interfacing", "REST APIs"]),
            ("ESP32 Low-Power Smart Energy Monitor", ["ESP32", "Embedded C", "I2C", "Computer Networks"]),
        ],
    }

    stage_templates = [
        ("Requirements & Architecture", "Define functional scope, inputs/outputs, and module layout.", 60, "learn"),
        ("Core Implementation", "Build the primary feature slice cleanly following best practices.", 120, "implement"),
        ("Integration & Edge Cases", "Connect components, handle invalid inputs, and resolve edge cases.", 90, "implement"),
        ("Testing & Verification", "Add automated or reproducible checks verifying key requirements.", 75, "practice"),
        ("Documentation & Portfolio Review", "Write a clear README explaining architecture, trade-offs, and usage.", 45, "revise"),
    ]

    projects = []
    for r in roles:
        rid = r["role_id"]
        title_list = projects_by_role.get(r["title"], [])
        for p_idx, (p_title, p_skills) in enumerate(title_list, start=1):
            pid = f"proj-{rid}-{p_idx:02d}"
            stages = [
                {
                    "stage_id": f"{pid}-s{s_idx}",
                    "title": f"{p_title}: {st_name}",
                    "description": st_desc,
                    "estimated_minutes": st_min,
                    "activity_type": st_type,
                    "deliverable": f"Completed {st_name.lower()} for {p_title}.",
                }
                for s_idx, (st_name, st_desc, st_min, st_type) in enumerate(stage_templates, start=1)
            ]
            projects.append({
                "project_id": pid,
                "title": p_title,
                "role_ids": [rid],
                "role_title": r["title"],
                "skills": p_skills,
                "difficulty": "intermediate" if p_idx == 1 else "advanced",
                "estimated_minutes": sum(s["estimated_minutes"] for s in stages),
                "description": f"Hands-on portfolio project tailored for {r['title']} applying {', '.join(p_skills[:3])}.",
                "stages": stages,
                "dataset_version": "1.0",
            })
    return projects


def main() -> None:
    skills = json.loads((KB_DIR / "skills.json").read_text(encoding="utf-8"))
    roles = json.loads((KB_DIR / "career_roles.json").read_text(encoding="utf-8"))
    prereq_data = json.loads((KB_DIR / "skill_prerequisites.json").read_text(encoding="utf-8"))

    role_ids_by_skill: dict[str, list[str]] = {}
    for r in roles:
        for s in r["skills"]:
            role_ids_by_skill.setdefault(s["name"].lower(), []).append(r["role_id"])

    prereq_map = {e["skill"].lower(): e["requires"] for e in prereq_data["edges"]}
    skill_id_by_name = {s["name"].lower(): s["skill_id"] for s in skills}

    all_topics: list[dict] = []
    for s in skills:
        sname = s["name"]
        sid = s["skill_id"]
        cat = s["category"]
        rids = sorted(set(role_ids_by_skill.get(sname.lower(), [])))
        req_names = prereq_map.get(sname.lower(), [])
        prereq_ids = [
            f"topic-{skill_id_by_name[rn.lower()]}-01"
            for rn in req_names
            if rn.lower() in skill_id_by_name
        ]

        custom = CURATED_UNITS.get(sname)
        if custom:
            prev_id = None
            for idx, (title, atype, diff, mins, exercise, deliverable) in enumerate(custom, start=1):
                tid = f"topic-{sid}-{idx:02d}"
                deps = list(prereq_ids) if idx == 1 else ([prev_id] if prev_id else [])
                all_topics.append({
                    "topic_id": tid,
                    "skill_id": sid,
                    "skill_name": sname,
                    "category": cat,
                    "role_ids": rids,
                    "title": title,
                    "description": f"Specific {sname} unit: {title}.",
                    "learning_objective": f"Understand and apply: {title}.",
                    "practical_exercise": exercise,
                    "expected_output": deliverable,
                    "completion_criteria": f"Completed: {deliverable}.",
                    "difficulty": diff,
                    "prerequisite_topic_ids": deps,
                    "estimated_minutes": mins,
                    "activity_type": atype,
                    "dataset_version": "2.0",
                })
                prev_id = tid
        else:
            all_topics.extend(build_generic_specific_units(sname, sid, cat, rids, prereq_ids))

    topics_path = KB_DIR / "learning_topics.json"
    topics_path.write_text(json.dumps(all_topics, indent=2) + "\n", encoding="utf-8")

    projects = build_projects(roles)
    projects_path = KB_DIR / "roadmap_projects.json"
    projects_path.write_text(json.dumps(projects, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote {len(all_topics)} rich learning topics across {len(skills)} skills -> {topics_path}")
    print(f"Wrote {len(projects)} multi-stage projects across {len(roles)} roles -> {projects_path}")


if __name__ == "__main__":
    main()
