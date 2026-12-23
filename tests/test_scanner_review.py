"""Scanner review with synthetic labels only."""
import unittest
import test_stabilization as fixtures


class ScannerReview(unittest.TestCase):
    setUpClass = classmethod(fixtures.StabilizationTests.setUpClass.__func__)
    tearDownClass = classmethod(fixtures.StabilizationTests.tearDownClass.__func__)
    setUp = fixtures.StabilizationTests.setUp
    tearDown = fixtures.StabilizationTests.tearDown
    fresh = fixtures.StabilizationTests.fresh
    seeded = fixtures.StabilizationTests.seeded

    def draft(self, confidence=95):
        pg = self.seeded()
        pg.set_viewport_size({'width': 412, 'height': 915})
        pg.evaluate("""async confidence=>{
          openScanModal();
          const frame=document.querySelector('#canvas');
          frame.width=400; frame.height=120;
          window.Tesseract={recognize:async image=>{
            window.enhancedWidth=image.width;
            return {data:{text:'sugar, salt', confidence}};
          }};
          await onProcessScanClick();
        }""", confidence)
        return pg

    def test_real_local_reader(self):
        pg = self.seeded()
        pg.evaluate("""async ()=>{
          openScanModal();
          const c=document.createElement('canvas');
          c.width=1000;c.height=240;
          const ctx=c.getContext('2d');
          ctx.fillStyle='white';ctx.fillRect(0,0,1000,240);
          ctx.fillStyle='black';ctx.font='bold 72px Arial';
          ctx.fillText('Ingredients: Milk, Salt',40,145);
          await processImage(await new Promise(resolve=>c.toBlob(resolve)));
        }""")
        self.assertIn('milk', pg.locator('#labelDraft').input_value().lower(),
                      pg.locator('#scanStatus').inner_text())
        self.assertTrue(pg.locator('#checkLabel').is_disabled())
        self.assertNotIn('Found', pg.locator('#scanResults').inner_text())

    def test_edit_resets_confirmation_and_checks_corrected_text(self):
        pg = self.draft()
        self.assertEqual(pg.evaluate('enhancedWidth'), 800)
        self.assertEqual(pg.locator('#scanResults').inner_text(), '')
        pg.locator('#labelVerified').check()
        pg.locator('#labelDraft').fill('milk, salt')
        self.assertTrue(pg.locator('#checkLabel').is_disabled())
        pg.locator('#labelVerified').check()
        pg.locator('#checkLabel').click()
        self.assertIn('Found 1 intolerance', pg.locator('#scanResults').inner_text())

    def test_uncertain_text_requires_correction(self):
        pg = self.draft(12)
        self.assertEqual(pg.locator('#labelDraft').input_value(), 'sugar, salt')
        pg.locator('#labelVerified').check()
        self.assertTrue(pg.locator('#checkLabel').is_disabled())
        pg.locator('#labelDraft').fill('milk, salt')
        pg.locator('#labelVerified').check()
        self.assertTrue(pg.locator('#checkLabel').is_enabled())

    def test_profile_change_and_partial_lists_block_submission(self):
        pg = self.draft()
        for text in ['salt,', 'salt…', 'salt,' * 50 + 'milk', 'salt, 123']:
            pg.locator('#labelDraft').fill(text)
            pg.locator('#labelVerified').check()
            self.assertTrue(pg.locator('#checkLabel').is_disabled())
        pg.locator('#labelDraft').fill('milk')
        pg.locator('#labelVerified').check()
        pg.evaluate("selectPet('Synthetic B');document.querySelector('#checkLabel')?.click()")
        self.assertNotIn('conflicts detected', pg.locator('#scanResults').inner_text())

    def test_reader_error_manual_recovery(self):
        pg = self.seeded()
        pg.evaluate("""async ()=>{
          openScanModal();Object.assign(document.querySelector('#canvas'),{width:20,height:20});
          window.Tesseract=undefined;await onProcessScanClick();
        }""")
        self.assertIn('reader failed', pg.locator('#scanStatus').inner_text())
        pg.locator('#labelDraft').fill('milk')
        pg.locator('#labelVerified').check()
        pg.locator('#checkLabel').click()
        self.assertIn('Found 1 intolerance', pg.locator('#scanResults').inner_text())

    def test_retake_discards_pending_response(self):
        pg = self.seeded()
        pg.evaluate("""async ()=>{
          openScanModal();Object.assign(document.querySelector('#canvas'),{width:20,height:20});
          let finish;
          window.Tesseract={recognize:()=>new Promise(resolve=>finish=resolve)};
          const task=onProcessScanClick();
          retakePhoto();finish({data:{text:'milk',confidence:98}});await task;
        }""")
        self.assertEqual(pg.locator('#labelDraft').count(), 0)
        self.assertEqual(pg.locator('#scanResults').inner_text(), '')

    def test_file_picker_uses_selected_image_and_retries_it(self):
        pg = self.seeded()
        pg.set_viewport_size({'width': 412, 'height': 915})
        pg.evaluate("""async ()=>{
          openScanModal();
          const c=document.querySelector('#canvas');
          c.width=600;c.height=200;
          window.Tesseract={recognize:async image=>{
            window.readerWidths.push(image.width);
            return {data:{text:'wheat, milk',confidence:95}};
          }};
          window.readerWidths=[];
          const transfer=new DataTransfer();
          const blob=await new Promise(resolve=>document.createElement('canvas').toBlob(resolve));
          transfer.items.add(new File([blob],'label.png',{type:'image/png'}));
          const picker=document.querySelector('#fileInput');
          picker.files=transfer.files;
          picker.dispatchEvent(new Event('change'));
        }""")
        pg.locator('#labelDraft').wait_for(timeout=5000)
        self.assertTrue(pg.locator('#photoPreview').is_visible())
        pg.locator('#processPhoto').click()
        pg.locator('#labelDraft').wait_for(timeout=5000)
        self.assertEqual(pg.evaluate('readerWidths'), [600, 600])
        pg.locator('#retakePhoto').click()
        self.assertEqual(pg.locator('#labelDraft').count(), 0)
        self.assertFalse(pg.locator('#photoPreview').is_visible())
