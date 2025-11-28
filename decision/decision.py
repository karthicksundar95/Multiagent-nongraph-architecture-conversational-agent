import os
import json
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
import re
from mcp_servers.multiMCP import MultiMCP


class Decision:
    def __init__(self, decision_prompt_path: str, multi_mcp: MultiMCP, api_key: str | None = None, model: str = "gpt-4o-mini",  ):
        load_dotenv(override=True)  # Override system env vars with .env file
        self.decision_prompt_path = decision_prompt_path
        self.multi_mcp = multi_mcp

        self.api_key = api_key or os.getenv("OPENAI_API_KEY") or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY or GEMINI_API_KEY not found in environment or explicitly provided.")
        self.client = OpenAI(api_key=self.api_key)
        self.model = model
        

    def run(self, decision_input: dict) -> dict:
        prompt_template = Path(self.decision_prompt_path).read_text(encoding="utf-8")
        function_list_text = self.multi_mcp.tool_description_wrapper()
        tool_descriptions = "\n".join(f"- `{desc.strip()}`" for desc in function_list_text)
        tool_descriptions = "\n\n### The ONLY Available Tools\n\n---\n\n" + tool_descriptions
        full_prompt = f"{prompt_template.strip()}\n{tool_descriptions}\n\n```json\n{json.dumps(decision_input, indent=2)}\n```"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": full_prompt}
                ],
                temperature=0.7
            )
        except Exception as e:
            print(f"🚫 Decision LLM ServerError: {e}")
            return {
                "step_index": 0,
                "description": "Decision model unavailable: server overload.",
                "type": "NOP",
                "code": "",
                "conclusion": "",
                "plan_text": ["Step 0: Decision model returned a 503. Exiting to avoid loop."],
                "raw_text": str(e)
            }

        raw_text = response.choices[0].message.content.strip()
        
        # Debug: Print raw response for troubleshooting
        print(f"🔍 Decision LLM Raw Response (first 500 chars):\n{raw_text[:500]}\n")

        try:
            # Try to find JSON in code block first
            match = re.search(r"```json\s*(\{.*?)\s*```", raw_text, re.DOTALL)
            if not match:
                # Try to find JSON without code blocks - use balanced braces
                # Find the first { and try to match to the last }
                brace_start = raw_text.find('{')
                if brace_start != -1:
                    # Count braces to find the matching closing brace
                    brace_count = 0
                    brace_end = brace_start
                    for i, char in enumerate(raw_text[brace_start:], start=brace_start):
                        if char == '{':
                            brace_count += 1
                        elif char == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                brace_end = i
                                break
                    if brace_count == 0:
                        json_block = raw_text[brace_start:brace_end + 1]
                        match = type('Match', (), {'group': lambda x: json_block})()
                    else:
                        raise ValueError("No complete JSON block found")
                else:
                    raise ValueError("No JSON block found")
                print("⚠️ No JSON code block found, trying to extract JSON from text...")

            json_block = match.group(1) if hasattr(match, 'group') else match
            try:
                output = json.loads(json_block)
            except json.JSONDecodeError as e:
                print(f"⚠️ JSON decode failed: {e}")
                print(f"🔍 JSON block (first 1000 chars): {json_block[:1000]}")
                print(f"🔍 JSON block length: {len(json_block)} chars")

                # Try to parse as much as possible using raw_decode
                partial_output = {}
                decoder = json.JSONDecoder()
                try:
                    # Try to decode as much as possible
                    obj, idx = decoder.raw_decode(json_block)
                    partial_output = obj
                    print(f"✅ Partially parsed JSON (up to char {idx} of {len(json_block)})")
                except json.JSONDecodeError:
                    # If raw_decode fails, try to extract fields manually
                    # Extract plan_text
                    plan_match = re.search(r'"plan_text"\s*:\s*\[(.*?)\]', json_block, re.DOTALL)
                    if plan_match:
                        try:
                            plan_text = json.loads(f'[{plan_match.group(1)}]')
                            partial_output["plan_text"] = plan_text
                        except:
                            pass
                    
                    # Extract step_index
                    step_idx_match = re.search(r'"step_index"\s*:\s*(\d+)', json_block)
                    if step_idx_match:
                        partial_output["step_index"] = int(step_idx_match.group(1))
                    
                    # Extract description
                    desc_match = re.search(r'"description"\s*:\s*"([^"]*)"', json_block)
                    if desc_match:
                        partial_output["description"] = desc_match.group(1)
                    
                    # Extract type
                    type_match = re.search(r'"type"\s*:\s*"([^"]*)"', json_block)
                    if type_match:
                        partial_output["type"] = type_match.group(1)
                    
                    # Extract code - handle multi-line strings with escaped quotes
                    # Look for code field, which might be multi-line
                    code_match = re.search(r'"code"\s*:\s*"((?:[^"\\]|\\.|\\n)*)"', json_block, re.DOTALL)
                    if not code_match:
                        # Try with triple quotes or different formats
                        code_match = re.search(r'"code"\s*:\s*"""([^"]*)"""', json_block, re.DOTALL)
                    if code_match:
                        code_value = code_match.group(1)
                        # Unescape the string
                        try:
                            code_value = bytes(code_value, "utf-8").decode("unicode_escape")
                        except:
                            pass
                        partial_output["code"] = code_value
                    
                    # Extract conclusion
                    concl_match = re.search(r'"conclusion"\s*:\s*"([^"]*)"', json_block)
                    if concl_match:
                        partial_output["conclusion"] = concl_match.group(1)

                # Use partial output if we got anything useful
                if partial_output:
                    output = partial_output
                    output.setdefault("step_index", partial_output.get("step_index", 0))
                    output.setdefault("description", partial_output.get("description", "Recovered partial JSON from LLM."))
                    output.setdefault("type", partial_output.get("type", "CODE" if partial_output.get("code") else "NOP"))
                    output.setdefault("code", partial_output.get("code", ""))
                    output.setdefault("conclusion", partial_output.get("conclusion", ""))
                    output.setdefault("plan_text", partial_output.get("plan_text", ["Step 0: Partial plan recovered due to JSON decode error."]))
                    output["raw_text"] = raw_text[:1000]
                    print(f"⚠️ Using partially recovered JSON with step_index={output.get('step_index')}")
                else:
                    # Fallback: create minimal output
                    output = {
                        "step_index": 0,
                        "description": "Recovered partial JSON from LLM.",
                        "type": "NOP",
                        "code": "",
                        "conclusion": "",
                        "plan_text": ["Step 0: Partial plan recovered due to JSON decode error."],
                        "raw_text": raw_text[:1000]
                    }

            # Handle flattened or nested format
            # Check for "next_step" first (mid-session format)
            if "next_step" in output:
                output.update(output.pop("next_step"))
            # Check for "step" (initial planning format)
            elif "step" in output:
                step_data = output.pop("step")
                output.update(step_data)

            defaults = {
                "step_index": 0,
                "description": "Missing from LLM response",
                "type": "NOP",
                "code": "",
                "conclusion": "",
                "plan_text": ["Step 0: No valid plan returned by LLM."]
            }
            for key, default in defaults.items():
                output.setdefault(key, default)

            return output

        except Exception as e:
            print(f"❌ Unrecoverable exception while parsing LLM response: {str(e)}")
            print(f"🔍 Raw text (first 1000 chars): {raw_text[:1000]}")
            return {
                "step_index": 0,
                "description": f"Exception while parsing LLM output: {str(e)}",
                "type": "NOP",
                "code": "",
                "conclusion": "",
                "plan_text": ["Step 0: Exception occurred while processing LLM response."],
                "raw_text": raw_text[:1000] if 'raw_text' in locals() else "N/A"
            }





