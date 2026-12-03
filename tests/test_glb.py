import pathlib, subprocess, sys, tempfile, unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"tools"))
from check_glb import validate
class GLBTest(unittest.TestCase):
    def test_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"fixture.glb"
            subprocess.run([sys.executable,"tools/make_fixture.py",str(p)],check=True)
            self.assertEqual(validate(p)["channels"],16)
            data=p.read_bytes()
            p.write_bytes(b"invalid")
            with self.assertRaises(ValueError):validate(p)
            p.write_bytes(data[:-1])
            with self.assertRaises(ValueError):validate(p)
if __name__=="__main__":unittest.main()
