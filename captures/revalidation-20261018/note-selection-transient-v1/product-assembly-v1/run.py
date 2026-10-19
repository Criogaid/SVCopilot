import sys
from pathlib import Path
root=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(root/'tools'))
import verify_pending_product_assembly as compare
compare.BATCH=root/'captures/revalidation-20261018/note-selection-transient-v1'
compare.main()
