"""
Clasificador de documentos usando LLM (Large Language Model).

Usa Azure OpenAI para clasificar documentos automáticamente basándose
en el nombre del archivo y el contenido.
"""

import json
from typing import Optional

from openai import AsyncAzureOpenAI

from src.ingestion.classifiers.base_classifier import BaseClassifier, ClassificationResult
from src.ingestion.config.doc_types import DOC_TYPES, DOC_TYPE_DEFINITIONS, DocType


class LLMClassifier(BaseClassifier):
    """Clasificador que usa LLM para categorizar documentos."""
    
    def __init__(
        self,
        openai_client: AsyncAzureOpenAI,
        deployment_name: str,
        temperature: float = 0.1,
        max_content_chars: int = 2000
    ):
        """
        Inicializa el clasificador LLM.
        
        Args:
            openai_client: Cliente de Azure OpenAI configurado
            deployment_name: Nombre del deployment del modelo LLM
            temperature: Temperatura para el LLM (0.0-1.0, menor = más determinístico)
            max_content_chars: Máximo de caracteres de contenido para enviar al LLM
        """
        self._client = openai_client
        self._deployment = deployment_name
        self._temperature = temperature
        self._max_content_chars = max_content_chars
    
    @property
    def supported_doc_types(self) -> list[str]:
        """Lista de doc_types que puede identificar."""
        return DOC_TYPES
    
    async def classify(
        self,
        filename: str,
        content: str,
        **kwargs
    ) -> ClassificationResult:
        """
        Clasifica un documento usando LLM.
        
        Args:
            filename: Nombre del archivo
            content: Contenido del documento (texto extraído)
            **kwargs: Parámetros adicionales (no usados actualmente)
            
        Returns:
            ClassificationResult con doc_type y rationale
        """
        # Limitar contenido
        content_preview = content[:self._max_content_chars]
        
        # Construir prompt del sistema
        system_prompt = self._build_system_prompt()
        
        # Construir prompt del usuario
        user_prompt = f"""Clasifica este documento:

NOMBRE DEL ARCHIVO:
{filename}

CONTENIDO (preview):
{content_preview}

Responde SOLO con JSON válido, sin markdown ni explicaciones adicionales."""
        
        try:
            response = await self._client.chat.completions.create(
                model=self._deployment,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=self._temperature,
                max_tokens=200
            )
            
            raw_response = response.choices[0].message.content.strip()
            
            # Limpiar markdown si existe
            if raw_response.startswith("```"):
                lines = raw_response.split('\n')
                raw_response = '\n'.join([l for l in lines if not l.startswith("```")])
            
            # Parsear JSON
            result = json.loads(raw_response)
            
            doc_type = result.get("doc_type", DocType.OTRO.value)
            rationale = result.get("rationale", "clasificación automática")
            confidence = result.get("confidence", 0.8)
            
            # Validar que sea un doc_type válido
            if doc_type not in DOC_TYPES:
                doc_type = DocType.OTRO.value
                rationale = f"tipo inválido: {doc_type}, usando 'otro'"
                confidence = 0.5
            
            return ClassificationResult(
                doc_type=doc_type,
                confidence=confidence,
                rationale=rationale,
                metadata={
                    "llm_deployment": self._deployment,
                    "temperature": self._temperature,
                    "content_preview_length": len(content_preview)
                }
            )
            
        except json.JSONDecodeError as e:
            # Fallback si el JSON es inválido
            return ClassificationResult(
                doc_type=DocType.OTRO.value,
                confidence=0.3,
                rationale=f"error parsing JSON: {str(e)[:50]}",
                metadata={"error": "json_decode_error"}
            )
        
        except Exception as e:
            # Fallback genérico
            return ClassificationResult(
                doc_type=DocType.OTRO.value,
                confidence=0.1,
                rationale=f"error: {str(e)[:50]}",
                metadata={"error": str(type(e).__name__)}
            )
    
    def _build_system_prompt(self) -> str:
        """Construye el prompt del sistema para clasificación."""
        
        # Formatear definiciones
        definitions_text = "\n".join([
            f"- {doc_type}: {definition}"
            for doc_type, definition in DOC_TYPE_DEFINITIONS.items()
        ])
        
        return f"""Eres un experto clasificador de documentos de proyectos de software y consultoría.

Tu tarea es clasificar el tipo de documento basándote en:
1. El nombre del archivo
2. El contenido del documento

CATEGORÍAS VÁLIDAS (doc_type):
{json.dumps(DOC_TYPES, indent=2)}

DEFINICIONES:
{definitions_text}

INSTRUCCIONES:
- Analiza el nombre del archivo y el contenido
- Elige la categoría MÁS ESPECÍFICA posible
- Si no estás seguro, usa 'otro'
- Sé conciso en la explicación (máximo 100 caracteres)

RESPONDE SOLO CON UN JSON VÁLIDO:
{{
  "doc_type": "tipo_clasificado",
  "confidence": 0.95,
  "rationale": "breve explicación de por qué"
}}

NO incluyas markdown (```json), solo el JSON puro."""
