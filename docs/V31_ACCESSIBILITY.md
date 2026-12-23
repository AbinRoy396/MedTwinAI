# V3.1 accessibility

The [Playwright fixture](../frontend/e2e/twin.spec.ts) checks horizontal containment for evidence, anatomy and trend details at 320x568, 360x800, 390x844, 430x932, 768x1024, 1024x768, 1366x768, 1440x900 and 1920x1080. [27 screenshots](v31) use fictional data. Axe scanned the open evidence region with one disclosure expanded. Zero violations observed in that state. No full-site conformance claim. Assistive technology, zoom and user sessions remain open.

The final local fixture also pressed End, Home and ArrowRight on the zoom slider and verified 150%, 75% and return to 100%. It reached the trends summary through the research toolbar and checked keyboard focus. Six tests passed in 18.9 seconds after rebuilding.
