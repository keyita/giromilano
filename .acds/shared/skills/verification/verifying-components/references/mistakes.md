# The ten mistakes

The skill was distilled from a proving run that made each of these
mistakes once. The lessons are stated so they apply to any component, not
only the one that paid for them.

| # | What happened | Why it happened | The lesson |
|---|---------------|-----------------|------------|
| 1 | The owner was told a page reload was enough to see the card, without anyone having seen the real list | the reasoning was server-side: the file was served, the page named it | The server side proves nothing about the interface. Run T6 before any sentence about what a person will see. |
| 2 | A dashboard of the copy was empty after being written by API, though it had been reported as showing four cards | the configuration was saved without `views`; the save returned success | A write that succeeds is not a result: read it back, then open the page (T6). |
| 3 | A worker reported a defect fixed, with 64 proof pictures | the pictures showed the card without an account | Look at the proof pictures before counting them; then measure again in the real interface. |
| 4 | Three rounds were spent on «the database cannot be opened» | the path had been typed with a hyphen instead of an underscore | Read the error line and the path before suspecting the device. |
| 5 | The first checksum of the installed files differed | BusyBox and the desktop sort differently | Compare one file at a time, with `LC_ALL=C` on both sides. |
| 6 | A comparison reported one value different | the provider was read minutes after the component's own refresh | Compare at the same moment (T4): right after the refresh marker moves. |
| 7 | The screenshot-only headless shell showed «Unable to connect» and lost the session | the page needs real time, and the session must be in the page's storage | T6 needs the full Chromium and its DevTools protocol, with `localStorage.hassTokens` written. |
| 8 | A hand-built stand-in for the card picker rendered nothing | the picker wants the real dashboard object | Do not rebuild the interface: press its real buttons. |
| 9 | `shadowRoot` was `null` on an element that clearly had content | that element keeps its content in the light DOM | Always walk with `element.shadowRoot \|\| element`. |
| 10 | A first attempt signed in through the sign-in return address, and was abandoned | it did not hold | Writing the session into the page's storage is shorter, and it works. |
