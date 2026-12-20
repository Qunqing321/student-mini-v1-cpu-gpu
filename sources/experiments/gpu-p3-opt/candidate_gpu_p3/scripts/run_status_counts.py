import re
from collections import Counter
from pathlib import Path
text = Path('/mnt/c/Users/gg060/.local/share/opencode/shell/f24a3efdb3efc831824d73ebdf3dd38ea6c2a306/sh_25a80f7ee001qa1J1sVvr3eZK6.out').read_text(errors='replace')
c = Counter(int(m) for m in re.findall(r'^STUDENT_GPU ordinal=\d+ status=(-?\d+)', text, re.M))
print(c)
