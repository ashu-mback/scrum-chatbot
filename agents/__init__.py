# Agents package for Scrum Assistant POC
# Optional imports with error handling

# Core imports (may fail if dependencies missing)
DataSyncAgent = None
QueryAgent = None
ChartGenerator = None
NLUEngine = None
QueryWrappers = None
QueryAnalyzer = None
StoredProcedures = None

IMPORT_ERRORS = {}

# Try importing DataSyncAgent
try:
    from .data_sync import DataSyncAgent
except ImportError as e:
    IMPORT_ERRORS['DataSyncAgent'] = str(e)

# Try importing QueryAgent
try:
    from .query_agent import QueryAgent
except ImportError as e:
    IMPORT_ERRORS['QueryAgent'] = str(e)

# Try importing ChartGenerator
try:
    from .charts import ChartGenerator
except ImportError as e:
    IMPORT_ERRORS['ChartGenerator'] = str(e)

# Try importing NLUEngine
try:
    from .nlu_engine import NLUEngine
except ImportError as e:
    IMPORT_ERRORS['NLUEngine'] = str(e)

# Try importing new dynamic query components
try:
    from .query_wrappers import QueryWrappers
except ImportError as e:
    IMPORT_ERRORS['QueryWrappers'] = str(e)

try:
    from .analysis_template import QueryAnalyzer
except ImportError as e:
    IMPORT_ERRORS['QueryAnalyzer'] = str(e)

try:
    from .stored_procedures import StoredProcedures
except ImportError as e:
    IMPORT_ERRORS['StoredProcedures'] = str(e)

# Legacy compatibility
NLU_IMPORT_ERROR = IMPORT_ERRORS.get('NLUEngine')

__all__ = [
    'DataSyncAgent',
    'QueryAgent',
    'ChartGenerator',
    'NLUEngine',
    'QueryWrappers',
    'QueryAnalyzer',
    'StoredProcedures',
    'IMPORT_ERRORS',
    'NLU_IMPORT_ERROR'
]
