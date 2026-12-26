# Evaluation

**Result: the visual bar was not met.** 7.3 out of 10 against a target of 9. The technical and functional bars were met.

| Check | Bar | Result |
| --- | --- | --- |
| Mobile Lighthouse performance | 90 | 100 |
| Lighthouse accessibility, best practices, SEO | SEO 95 | 100, 100, 100 |
| LCP and CLS | 2.5 s and 0.1 | 1.5 s and 0 |
| axe, 4 states at 375 and 1440 px | No serious issues | No issues |
| Browser checks at 375, 768 and 1440 px | All pass | 77 of 77 |
| Dependency audit | No high or critical | No known issues |
| Deployed image | 8 | 8 on desktop, 7 on phones |
| Visual rubric | 9 | **7.3** |

**Stretch outcomes (first review):** all three passed.
- S1: dot counts matched the server for every record type.
- S2: a real upgrade in 3 clicks. It is 2 clicks after round 1.
- S3: the reviewer waited out the full five-minute countdown and the form accepted attempts again.

**Exception:** browsers log a console line for expected 401, 409, 422 and 429 replies. Nothing else is logged.

**Not measured:** Firefox, Safari, real phones, screen readers, and the reference sites' own scores. Lighthouse ran on a local server, so real network speed is not included.
