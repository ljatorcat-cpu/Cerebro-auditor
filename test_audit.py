import unittest
from audit import validate, unique, audit
from unittest.mock import patch, MagicMock
import json

class Tests(unittest.TestCase):
    def setUp(self):
        self.req={"A":"Include title"}
        self.result={"criterios":[{"id":"A","estado":"conforme","evidencia":"Title is present"}],"automatizacion":"Check required fields automatically."}
    def test_valid(self):
        self.assertEqual(validate(self.result,self.req),{"A":"conforme"})
    def test_omission(self):
        self.result["criterios"]=[]
        with self.assertRaises(ValueError): validate(self.result,self.req)
    def test_duplicate(self):
        self.result["criterios"]*=2
        with self.assertRaises(ValueError): validate(self.result,{"A":"a","B":"b"})
    def test_false_approval(self):
        self.result["criterios"][0]["estado"]="aprobado"
        with self.assertRaises(ValueError): validate(self.result,self.req)
    def test_invalid_json(self):
        with self.assertRaises(ValueError): json.loads('{"a":1,"a":2}',object_pairs_hook=unique)
    def test_missing_evidence(self):
        self.result["criterios"][0]["evidencia"]=""
        with self.assertRaises(ValueError): validate(self.result,self.req)
    def test_api_blocks_uncertainty(self):
        self.result["criterios"][0]["estado"]="no_verificable"
        data={"model":"deepseek-v4-pro","id":"fixture","choices":[{"finish_reason":"stop","message":{"content":json.dumps(self.result)}}]}
        with patch.dict("os.environ",{"DEEPSEEK_API_KEY":"fixture"}), patch("urllib.request.urlopen") as mock:
            mock.return_value.__enter__.return_value=MagicMock(read=lambda:json.dumps(data))
            self.assertEqual(audit(self.req,"Title")["dictamen"],"BLOQUEADO")
    def test_truncation_diagnostics(self):
        data={"model":"deepseek-v4-pro","id":"fixture","usage":{"completion_tokens":16384},"choices":[{"finish_reason":"length","message":{"content":"not complete"}}]}
        with patch.dict("os.environ",{"DEEPSEEK_API_KEY":"fixture"}), patch("urllib.request.urlopen") as mock:
            mock.return_value.__enter__.return_value=MagicMock(read=lambda:json.dumps(data))
            with self.assertRaisesRegex(RuntimeError,"reason=length; completion_tokens=16384"):
                audit(self.req,"Title")
            payload=json.loads(mock.call_args.args[0].data)
            self.assertEqual(payload["max_tokens"],16384)
            self.assertEqual(payload["reasoning_effort"],"max")
if __name__=="__main__": unittest.main()
