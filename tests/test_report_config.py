import unittest
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ReportConfigTests(unittest.TestCase):
    def test_plans_write_detailed_xml_results(self):
        for name in ("mqtt-local", "mqtt-public"):
            with self.subTest(plan=name):
                plan = ET.parse(ROOT / "src" / "test" / "jmeter" / (name + ".jmx"))
                writers = plan.findall(".//ResultCollector[@guiclass='SimpleDataWriter']")
                self.assertEqual(len(writers), 1)
                self.assertEqual(writers[0].find("./stringProp[@name='filename']").text,
                                 "${__P(JtlPath,)}" + name + ".jtl")
                config = writers[0].find("./objProp/value")
                for field in ("xml", "assertions", "samplerData", "responseData", "subresults"):
                    self.assertEqual(config.find(field).text, "true")

    def test_ant_report_handles_mqtt_samples_and_failures(self):
        ant = shutil.which("ant")
        self.assertIsNotNone(ant, "Apache Ant is required to test the report")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            for name in ("build.xml", "jmeter-results-detail-report_21.xsl",
                         "xalan-2.7.3.jar", "serializer-2.7.3.jar",
                         "expand.png", "collapse.png"):
                shutil.copy(ROOT / "report" / name, output / name)
            (output / "mqtt.jtl").write_text(
                '<testResults><sample lb="MQTT Sub sampler" s="true" t="1" />'
                '<sample lb="MQTT Sub sampler" s="false" t="2" rc="500" rm="Error">'
                '<assertionResult><failure>true</failure><error>false</error>'
                '<failureMessage>payload mismatch</failureMessage></assertionResult>'
                '<responseData>bad &lt;payload&gt;</responseData></sample></testResults>',
                encoding="utf-8",
            )
            subprocess.run([ant, "-Dtest=mqtt"], cwd=output, check=True,
                           capture_output=True, text=True)
            report = (output / "mqtt.html").read_text(encoding="utf-8")
            for value in ("MQTT Sub sampler #1", "MQTT Sub sampler #2",
                          "payload mismatch", "bad &lt;payload&gt;"):
                self.assertIn(value, report)
            self.assertNotIn("bad <payload>", report)


if __name__ == "__main__":
    unittest.main()
