"""
VLM Evaluator for design quality assessment.

Uses Vision Language Models (VLM) to evaluate UI/UX design quality.
"""

import base64
import json
import logging
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)


class VLMEvaluator:
    """
    Evaluates design quality using Vision Language Models.
    
    Supports multiple VLM providers:
    - OpenAI (GPT-4o, GPT-4-turbo)
    - Anthropic (Claude Sonnet 4)
    - Google (Gemini 2.0 Flash)
    """
    
    # Design evaluation criteria
    DESIGN_CRITERIA = [
        "visual_hierarchy",      # Clear structure and organization
        "color_harmony",         # Color scheme consistency
        "typography",            # Text readability and style
        "whitespace_usage",      # Effective use of spacing
        "consistency",           # UI element uniformity
        "accessibility",         # Contrast, sizes, WCAG compliance
        "modernity",             # Contemporary design trends
        "usability",             # Intuitive navigation and interaction
    ]
    
    def __init__(
        self,
        provider: str = "openai",
        model: Optional[str] = None,
        api_key: Optional[str] = None
    ):
        """
        Initialize VLM evaluator.
        
        Args:
            provider: VLM provider ("openai", "anthropic", "google")
            model: Model name (uses default if None)
            api_key: API key (uses env var if None)
        """
        self.provider = provider.lower()
        self.api_key = api_key
        
        # Initialize client based on provider
        if self.provider == "openai":
            from openai import OpenAI
            self.client = OpenAI(api_key=api_key)
            self.model = model or "gpt-4o"
        
        elif self.provider == "anthropic":
            import anthropic
            self.client = anthropic.Anthropic(api_key=api_key)
            self.model = model or "claude-sonnet-4-20250514"
        
        elif self.provider == "google":
            import google.generativeai as genai
            if api_key:
                genai.configure(api_key=api_key)
            self.client = genai
            self.model = model or "gemini-2.0-flash-exp"
        
        else:
            raise ValueError(
                f"Unknown provider: {provider}. "
                f"Supported: openai, anthropic, google"
            )
        
        logger.info(f"VLM Evaluator initialized: {self.provider}/{self.model}")
    
    def evaluate_design(
        self,
        screenshot_bytes: bytes,
        page_name: str,
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Evaluate design quality of a screenshot.
        
        Args:
            screenshot_bytes: PNG/JPEG screenshot bytes
            page_name: Name/description of the page
            context: Additional context about the page
        
        Returns:
            {
                "overall_score": 7.5,
                "scores": {
                    "visual_hierarchy": 8,
                    "color_harmony": 7,
                    ...
                },
                "recommendations": ["...", "..."],
                "issues": ["...", "..."]
            }
        """
        logger.debug(f"Evaluating design: {page_name}")
        
        try:
            if self.provider == "openai":
                result = self._evaluate_openai(
                    screenshot_bytes, page_name, context
                )
            elif self.provider == "anthropic":
                result = self._evaluate_anthropic(
                    screenshot_bytes, page_name, context
                )
            elif self.provider == "google":
                result = self._evaluate_google(
                    screenshot_bytes, page_name, context
                )
            else:
                raise ValueError(f"Unknown provider: {self.provider}")
            
            logger.info(
                f"Design evaluated: {page_name} - "
                f"Score: {result.get('overall_score', 0):.1f}/10"
            )
            
            return result
        
        except Exception as e:
            logger.error(f"VLM evaluation failed: {e}")
            return self._get_error_result(str(e))
    
    def compare_screenshots(
        self,
        before_bytes: bytes,
        after_bytes: bytes,
        action_description: str
    ) -> Dict[str, Any]:
        """
        Compare two screenshots (before/after interaction).
        
        Args:
            before_bytes: Screenshot before action
            after_bytes: Screenshot after action
            action_description: Description of the action taken
        
        Returns:
            {
                "changed": true,
                "changes_detected": ["...", "..."],
                "expected": true,
                "analysis": "..."
            }
        """
        logger.debug(f"Comparing screenshots: {action_description}")
        
        try:
            if self.provider == "openai":
                result = self._compare_openai(
                    before_bytes, after_bytes, action_description
                )
            elif self.provider == "anthropic":
                result = self._compare_anthropic(
                    before_bytes, after_bytes, action_description
                )
            elif self.provider == "google":
                result = self._compare_google(
                    before_bytes, after_bytes, action_description
                )
            else:
                raise ValueError(f"Unknown provider: {self.provider}")
            
            return result
        
        except Exception as e:
            logger.error(f"Screenshot comparison failed: {e}")
            return {
                "changed": False,
                "error": str(e)
            }
    
    def _build_system_prompt(self) -> str:
        """Build system prompt for design evaluation."""
        criteria_list = "\n".join([
            f"{i+1}. {c.replace('_', ' ').title()}"
            for i, c in enumerate(self.DESIGN_CRITERIA)
        ])
        
        return f"""You are an expert UI/UX designer and accessibility specialist.

Evaluate the screenshot based on these criteria (rate 1-10 each):

{criteria_list}

Be strict but fair:
- Score 1-3: Poor design with major issues
- Score 4-6: Acceptable but needs improvement
- Score 7-8: Good design with minor issues
- Score 9-10: Excellent, professional design

Return ONLY valid JSON (no markdown, no extra text):
{{
  "overall_score": <average of all scores, rounded to 1 decimal>,
  "scores": {{
    "visual_hierarchy": <1-10>,
    "color_harmony": <1-10>,
    "typography": <1-10>,
    "whitespace_usage": <1-10>,
    "consistency": <1-10>,
    "accessibility": <1-10>,
    "modernity": <1-10>,
    "usability": <1-10>
  }},
  "recommendations": [
    "<actionable suggestion 1>",
    "<actionable suggestion 2>",
    "<actionable suggestion 3>"
  ],
  "issues": [
    "<critical problem 1>",
    "<critical problem 2>"
  ]
}}"""
    
    def _build_user_prompt(
        self,
        page_name: str,
        context: Optional[str]
    ) -> str:
        """Build user prompt for design evaluation."""
        prompt = f"Evaluate the design quality of this page: '{page_name}'"
        
        if context:
            prompt += f"\n\nContext: {context}"
        
        return prompt
    
    def _evaluate_openai(
        self,
        screenshot_bytes: bytes,
        page_name: str,
        context: Optional[str]
    ) -> Dict:
        """Evaluate using OpenAI GPT-4o."""
        b64_image = base64.b64encode(screenshot_bytes).decode('utf-8')
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": self._build_system_prompt()
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": self._build_user_prompt(page_name, context)
                        },
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{b64_image}",
                                "detail": "high"
                            }
                        }
                    ]
                }
            ],
            response_format={"type": "json_object"},
            max_tokens=2000,
            temperature=0.3  # Lower temperature for consistent scoring
        )
        
        content = response.choices[0].message.content
        return json.loads(content)
    
    def _evaluate_anthropic(
        self,
        screenshot_bytes: bytes,
        page_name: str,
        context: Optional[str]
    ) -> Dict:
        """Evaluate using Anthropic Claude."""
        b64_image = base64.b64encode(screenshot_bytes).decode('utf-8')
        
        response = self.client.messages.create(
            model=self.model,
            max_tokens=2000,
            temperature=0.3,
            system=self._build_system_prompt(),
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": b64_image
                            }
                        },
                        {
                            "type": "text",
                            "text": self._build_user_prompt(page_name, context)
                        }
                    ]
                }
            ]
        )
        
        content = response.content[0].text
        # Claude might wrap JSON in markdown
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        
        return json.loads(content)
    
    def _evaluate_google(
        self,
        screenshot_bytes: bytes,
        page_name: str,
        context: Optional[str]
    ) -> Dict:
        """Evaluate using Google Gemini."""
        import PIL.Image
        import io
        
        # Convert bytes to PIL Image
        image = PIL.Image.open(io.BytesIO(screenshot_bytes))
        
        model = self.client.GenerativeModel(self.model)
        
        prompt = f"""{self._build_system_prompt()}

{self._build_user_prompt(page_name, context)}"""
        
        response = model.generate_content(
            [prompt, image],
            generation_config={
                "temperature": 0.3,
                "max_output_tokens": 2000,
            }
        )
        
        content = response.text
        # Extract JSON from response
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()
        
        return json.loads(content)
    
    def _compare_openai(
        self,
        before_bytes: bytes,
        after_bytes: bytes,
        action: str
    ) -> Dict:
        """Compare screenshots using OpenAI."""
        before_b64 = base64.b64encode(before_bytes).decode('utf-8')
        after_b64 = base64.b64encode(after_bytes).decode('utf-8')
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "system",
                    "content": """Compare two screenshots (before and after an action).

Determine:
1. Did any visual change occur?
2. What specifically changed?
3. Does the change look expected/correct for the action?

Return ONLY valid JSON:
{
  "changed": <true/false>,
  "changes_detected": ["<change 1>", "<change 2>"],
  "expected": <true/false>,
  "analysis": "<brief explanation>"
}"""
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"Action: {action}"},
                        {"type": "text", "text": "BEFORE:"},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{before_b64}"
                            }
                        },
                        {"type": "text", "text": "AFTER:"},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/png;base64,{after_b64}"
                            }
                        }
                    ]
                }
            ],
            response_format={"type": "json_object"},
            max_tokens=1000
        )
        
        return json.loads(response.choices[0].message.content)
    
    def _compare_anthropic(self, before_bytes, after_bytes, action) -> Dict:
        """Compare screenshots using Anthropic Claude."""
        before_b64 = base64.b64encode(before_bytes).decode('utf-8')
        after_b64 = base64.b64encode(after_bytes).decode('utf-8')

        compare_prompt = f"""Compare two screenshots (before and after an action).

Action performed: {action}

Determine:
1. Did any visual change occur?
2. What specifically changed?
3. Does the change look expected/correct for the action?

Return ONLY valid JSON (no markdown):
{{
  "changed": <true/false>,
  "changes_detected": ["<change 1>", "<change 2>"],
  "expected": <true/false>,
  "analysis": "<brief explanation>"
}}"""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=1000,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": "BEFORE screenshot:"
                        },
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": before_b64
                            }
                        },
                        {
                            "type": "text",
                            "text": "AFTER screenshot:"
                        },
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": "image/png",
                                "data": after_b64
                            }
                        },
                        {
                            "type": "text",
                            "text": compare_prompt
                        }
                    ]
                }
            ]
        )

        content = response.content[0].text
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        return json.loads(content)

    def _compare_google(self, before_bytes, after_bytes, action) -> Dict:
        """Compare screenshots using Google Gemini."""
        import PIL.Image
        import io

        before_image = PIL.Image.open(io.BytesIO(before_bytes))
        after_image = PIL.Image.open(io.BytesIO(after_bytes))

        model = self.client.GenerativeModel(self.model)

        prompt = f"""Compare two screenshots (before and after an action).

Action performed: {action}

The first image is BEFORE, the second is AFTER.

Determine:
1. Did any visual change occur?
2. What specifically changed?
3. Does the change look expected/correct for the action?

Return ONLY valid JSON (no markdown):
{{
  "changed": <true/false>,
  "changes_detected": ["<change 1>", "<change 2>"],
  "expected": <true/false>,
  "analysis": "<brief explanation>"
}}"""

        response = model.generate_content(
            [prompt, before_image, after_image],
            generation_config={
                "temperature": 0.2,
                "max_output_tokens": 1000,
            }
        )

        content = response.text
        if "```json" in content:
            content = content.split("```json")[1].split("```")[0].strip()
        elif "```" in content:
            content = content.split("```")[1].split("```")[0].strip()

        return json.loads(content)
    
    def _get_error_result(self, error_msg: str) -> Dict:
        """Return error result structure."""
        return {
            "overall_score": 0.0,
            "scores": {criterion: 0 for criterion in self.DESIGN_CRITERIA},
            "recommendations": [],
            "issues": [f"Evaluation failed: {error_msg}"],
            "error": error_msg
        }
