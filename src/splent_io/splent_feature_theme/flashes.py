"""Which flashed messages a page already shows itself.

The public shell renders the page's content first and shows a flashed
message under the header only when the page has not shown it already, so a
contact form's own box and the shell never show the same message twice.
"""

import re

from markupsafe import escape


def page_shows_flash(page_content, message) -> bool:
    """True when ``message`` is the whole text of an element in the page.

    Whitespace around it is allowed, as templates often put ``{{ message }}``
    on a line of its own. The same words inside a sentence of body copy do
    not count, or the shell would drop the message and nobody would see it.
    """
    text = re.escape(str(escape(message)))
    return re.search(r">\s*" + text + r"\s*<", str(page_content)) is not None
