"""Two-pass scan behavior with synthetic data and no external network."""
import unittest
import test_stabilization as fixtures


class DirectResults(unittest.TestCase):
    setUpClass = classmethod(fixtures.StabilizationTests.setUpClass.__func__)
    tearDownClass = classmethod(fixtures.StabilizationTests.tearDownClass.__func__)
    setUp = fixtures.StabilizationTests.setUp
    tearDown = fixtures.StabilizationTests.tearDown
    fresh = fixtures.StabilizationTests.fresh
    seeded = fixtures.StabilizationTests.seeded

    def scan(self, pg, first, second):
        pg.set_viewport_size({'width': 412, 'height': 750})
        pg.evaluate("""async responses=>{
          openScanModal();
          const frame=document.querySelector('#canvas');
          frame.width=400; frame.height=240;
          frame.getContext('2d').fillRect(5,5,50,50);
          showPhotoPreview(frame);
          window.Tesseract={recognize:async (image,lang,options)=>{
            const value=responses.shift();
            if (!value) throw new Error('reader unavailable');
            options.logger({status:'recognizing text',progress:.42});
            if (value==='pause') await new Promise(resolve=>window.resumeScan=resolve);
            return {data:{text:value,confidence:value.includes('?')?10:95}};
          }};
          window.task=onProcessScanClick();
          if (!responses.includes('pause')) await window.task;
        }""", [first, second])
        return pg.locator('#scanStatus > .scan-summary')

    def test_either_pass_can_trigger_a_visible_warning_without_review(self):
        pg = self.seeded()
        for readings in [('milk?', 'salt'), ('salt', 'milk?'), (None, 'milk'), ('milk', None)]:
            with self.subTest(readings=readings):
                result = self.scan(pg, *readings)
                red = result.locator('.scan-conflict')
                self.assertIn('milk', red.inner_text())
                self.assertEqual(red.evaluate('e=>getComputedStyle(e).color'), 'rgb(152, 19, 19)')
                warning = result.locator('[role=status]')
                self.assertEqual(warning.evaluate('e=>getComputedStyle(e).backgroundColor'),
                                 'rgb(255, 243, 205)')
                self.assertFalse(pg.locator('#labelDraft').is_visible())
                self.assertNotIn('No listed conflicts', result.inner_text())
                self.assertTrue(result.evaluate('e=>{const r=e.getBoundingClientRect();'
                                                'return r.top>=0 && r.bottom<=innerHeight}'))

    def test_early_hit_and_progress_survive_until_profile_change(self):
        pg = self.seeded()
        self.scan(pg, 'milk', 'pause')
        pg.wait_for_function('!!window.resumeScan', timeout=3000)
        self.assertIn('enhanced… 42%', pg.locator('#scanProgress').inner_text())
        self.assertTrue(pg.locator('#scanStatus .scan-conflict').is_visible())
        pg.evaluate("selectPet('Synthetic B'); resumeScan(); window.task")
        self.assertEqual(pg.locator('.scan-conflict').count(), 0)
        self.assertIn('Synthetic B', pg.locator('#scanResults').inner_text())
        self.assertNotIn('milk', pg.locator('#scanResults').inner_text())
        self.assertEqual(pg.locator('.scan-summary').count(), 0)

    def test_union_deduplicates_and_respects_selected_profile(self):
        pg = self.seeded()
        before = pg.evaluate('profileStorageSnapshot()')
        result = self.scan(pg, 'milk, soy', 'milk, milk')
        self.assertEqual(result.inner_text().count('milk'), 1)
        self.assertNotIn('soy', result.inner_text())
        pg.locator('.scan-done').click()
        self.assertIn('milk', pg.locator('#scanResults').inner_text())
        self.assertEqual(before, pg.evaluate('profileStorageSnapshot()'))
        pg.evaluate("selectPet('Synthetic B')")
        result = self.scan(pg, 'milk', 'soy, milk')
        self.assertNotIn('milk', result.inner_text())
        self.assertIn('soy', result.inner_text())

    def test_incomplete_or_disagreeing_no_hit_never_gives_clearance(self):
        pg = self.seeded()
        for pair in [('salt,', 'salt,'), ('salt', 'sugar'), ('salt', None),
                     ('salt?', 'salt?'), ('m k, s t', 'm k, s t'), ('Nutrition Facts', 'Nutrition Facts'), ('', '')]:
            result = self.scan(pg, *pair)
            self.assertTrue(result.locator('[role=status]').is_visible())
            self.assertNotIn('No listed conflicts', result.inner_text())

    def test_late_hit_and_optional_edit_do_not_erase_automatic_warning(self):
        pg = self.seeded()
        text = 'salt,' * 51 + 'milk'
        result = self.scan(pg, text, text)
        self.assertIn('Incomplete scan', result.inner_text())
        pg.locator('.scan-tools > summary').click()
        pg.locator('#labelDraft').fill('salt')
        pg.locator('#partialLabel').click()
        self.assertIn('milk', result.locator('.scan-conflict').inner_text())

    def test_scan_another_stops_late_camera_stream_after_close(self):
        pg = self.seeded()
        self.scan(pg, 'milk', 'milk')
        pg.evaluate("""()=>{
          navigator.mediaDevices.getUserMedia=()=>new Promise(resolve=>{
            window.allow=()=>resolve({getTracks:()=>[{stop:()=>window.stopped=true}]});
          });
        }""")
        pg.locator('.scan-again').click()
        pg.locator('#closeScanner').click()
        pg.evaluate('allow()')
        pg.wait_for_function('window.stopped === true', timeout=3000)
        self.assertFalse(pg.locator('#scannerModule').is_visible())

    def test_camera_to_result_with_real_ocr(self):
        pg = self.seeded()
        pg.set_viewport_size({'width': 412, 'height': 850})
        pg.evaluate("""()=>{
          openScanModal();
          const label=document.createElement('canvas');
          label.width=1000; label.height=440;
          const ctx=label.getContext('2d');
          function draw(){
            ctx.fillStyle='#ffffef'; ctx.fillRect(0,0,1000,440);
            ctx.fillStyle='#111'; ctx.font='bold 62px Arial';
            ctx.fillText('Ingredients: Milk, Salt',45,185);
            ctx.fillText('Contains: Milk',45,285);
          }
          navigator.mediaDevices.getUserMedia=async()=>{
            const stream=label.captureStream(10);
            window.track=stream.getTracks()[0];
            draw(); window.tick=setInterval(draw,120);
            return stream;
          };
        }""")
        pg.locator('#startCamera').click()
        pg.wait_for_function("document.querySelector('#video').readyState>=2", timeout=10000)
        pg.locator('#capturePhoto').click()
        pg.evaluate('clearInterval(tick)')
        pg.locator('#processPhoto').click()
        pg.locator('.scan-done').wait_for(timeout=70000)
        self.assertIn('milk', pg.locator('#scanStatus .scan-conflict').inner_text())
        self.assertEqual('ended', pg.evaluate('track.readyState'))
        self.assertFalse(pg.locator('#labelDraft').is_visible())
        self.assertLess(pg.locator('#scanStatus').bounding_box()['y'],
                        pg.locator('#photoPreview').bounding_box()['y'])
