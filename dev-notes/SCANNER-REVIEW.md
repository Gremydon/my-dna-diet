# Review of the scanner changes after PR #3

## Controlled comparison

I used Chromium canvas labels with the same known text and English model for each engine. This isolates engine and preprocessing differences from changes in training data. PR #2 used Tesseract.js 2.1.1 from a CDN. PR #3 uses the local 6.0.1 build and a fast English model. The original Pixel 9a camera files were unavailable. Screenshots of results cannot establish the original image quality.

To repeat, draw “Ingredients: milk, sugar, wheat, soy, salt” at (12,45) on a white 560 × 80 canvas in #444 Arial. For each size read the canvas directly, then read the output of enhanceImageForOCR from c8053b6 (1120 × 160, grayscale, contrast and sharpening). Use the respective browser worker and WASM core (2.2.0 or 6.0.0 LSTM), with vendor/ocr/eng.traineddata.gz for both. Count exact ingredient names ignoring case and punctuation. Numbers in parentheses are OCR confidence.

| Font | v2 original | v2 enhanced | v6 original | v6 enhanced |
| --- | --- | --- | --- | --- |
| 22 px | 5/5 (95) | 5/5 (96) | 5/5 (95) | 5/5 (96) |
| 12 px | 5/5 (92) | 5/5 (95) | 5/5 (90) | 5/5 (95) |
| 9 px | 2/5 (48) | 4/5 (89) | 3/5 (46) | 4/5 (87) |

Neither change consistently reduced accuracy here. Both engines missed milk at 9 px even after enhancement (“mak”). These samples cannot rule out a regression with other models, glare, curvature, camera focus or different fonts. Keep the local engine and compare both readings on the device. Confidence only ranks drafts and cannot certify completeness.

## Pixel 9a review checklist

1. Photograph a can under indirect light and then with a reflection. Repeat with a flat package and a small-print list. Use the same saved photo for comparisons. Count missing ingredients and false matches against the printed list, especially allergens.
2. Choose **Crop ingredients**, tap opposite corners around the ingredients and allergen warnings, then **Process Photo**. Crop before resizing keeps more detail. Check **Use full photo**, retake, and upload a second file. Uploaded photos begin reading automatically. Cropping cancels the pending review.
3. Compare differing readings before editing. Choosing one replaces the current draft. Correct the text and verify the whole list. Edits clear confirmation. Test an unreadable word, a cut-off list, nutrition facts, more than 50 entries and missing profile data.
4. Try **Check readable words only** without confirming completeness. Check for an amber warning with and without a match. Verify that changing profiles discards the review and no scan changes stored intolerance data.

## Limits

Two sequential reads can take longer and share a 60-second deadline. The long edge is capped at 2400 pixels. There is no automatic cylinder flattening, photo stitching, translation or recovery of blown highlights. Rotate the can and check remaining sections manually. A crop can omit important warnings. The app cannot detect every omission or verify a user's confirmation.

Partial checks search the current draft for literal profile terms, ignoring case. They do not infer aliases or match short fragments of longer profile terms. Substrings can create false positives. The existing complete-list matcher remains separate. A partial result cannot establish safety. Always verify the entire printed label.
