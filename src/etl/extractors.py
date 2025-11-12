"""
Data extractors for ETL pipeline
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
import pandas as pd

from ..data_sources.registry import get_registry

logger = logging.getLogger(__name__)

class DataExtractor:
    """Data extraction component for ETL pipeline"""
    
    def __init__(self, registry):
        """
        Initialize data extractor
        
        Args:
            registry: Data source registry
        """
        self.registry = registry
        self.initialized_sources = {}
        
    def initialize_sources(self) -> List[str]:
        """Initialize all enabled data sources"""
        try:
            # Get all sources from registry
            source_types = self.registry.get_source_types()
            
            # Try to initialize all sources
            initialized = []
            for source_type in source_types:
                try:
                    # Create a default config for each source
                    config = self._get_default_config(source_type)
                    source = self.registry.create_source(source_type, config)
                    self.initialized_sources[source_type] = source
                    initialized.append(source_type)
                    logger.info(f"Initialized {source_type} data source")
                    
                except Exception as e:
                    logger.warning(f"Failed to initialize {source_type}: {e}")
                    continue
            
            logger.info(f"Initialized {len(initialized)} data sources")
            return initialized
            
        except Exception as e:
            logger.error(f"Error initializing data sources: {e}")
            return []
    
    def _get_default_config(self, source_type: str) -> Dict[str, Any]:
        """Get default configuration for a data source"""
        
        default_configs = {
            'yahoo_finance': {
                'source_name': 'Yahoo Finance',
                'source_type': 'financial',
                'api_endpoint': 'https://query1.finance.yahoo.com',
                'rate_limit_per_hour': 2000,
                'enabled': True,
                'timeout': 30,
                'max_retries': 3,
                'retry_delay': 60,
                'sources': ['NVDA', 'MSFT', 'GOOGL', 'AMZN', 'AAPL', 'META', 'TSLA', 'AMD', 'ORCL', 'TSM', 'AVGO', 'PLTR', 'ADBE', 'IBM', 'NOW', 'CRM', 'BIDU', 'ARM', 'AI', 'SNOW', 'UBER', 'LYFT', 'SQ', 'SHOP', 'ETSY', 'ROKU', 'ZM', 'CRWD', 'OKTA', 'DDOG', 'SPLK', 'FTNT', 'PANW', 'ZS', 'VRNS', 'TENB', 'CYBR', 'QLYS', 'TUFN', 'NET', 'FSLY', 'AKAM', 'CDN', 'CLDR', 'PATH', 'DOCN', 'HUBS', 'MDB', 'SNPS', 'CDNS', 'KLAC', 'AMAT', 'LRCX', 'VRSK', 'ANSS', 'MSCI', 'SPGI', 'MCO', 'FLT', 'VRSN', 'BR', 'URI', 'EXPO', 'MTD', 'ROP', 'TT', 'XYL', 'ITW', 'CMI', 'ETN', 'EMR', 'ROK', 'IR', 'PH', 'AOS', 'WTS', 'GWW', 'FAST', 'CAT', 'DE', 'PCAR', 'NSC', 'UNP', 'CSX', 'KSU', 'CNI', 'JBHT', 'ODFL', 'EXPD', 'FDX', 'UPS']
            },
            'reddit': {
                'source_name': 'Reddit',
                'source_type': 'social',
                'api_endpoint': 'https://www.reddit.com',
                'rate_limit_per_hour': 100,
                'enabled': True,
                'timeout': 30,
                'max_retries': 3,
                'retry_delay': 60,
                'subreddits': [
                'ArtificialInteligence', 'MachineLearning', 'technology', 'stocks',
                'deeplearning', 'neuralnetworks', 'ChatGPT', 'OpenAI',
                'NVIDIA', 'googleAI', 'microsoftAI', 'anthropic', 'artificial',
                'datascience', 'computervision', 'reinforcementlearning', 'NLP',
                'generativeAI', 'StableDiffusion', 'LocalLLaMA', 'MLQuestions'],
                'keywords': ['artificial intelligence', 'machine learning', 'AI', 'neural network', 'deep learning', 'LLM', 'GPT', 'transformer', 'generative AI', 'ChatGPT', 'OpenAI', 'NVIDIA', 'Google AI', 'Microsoft AI']
            },
            'hackernews': {
                'source_name': 'Hacker News',
                'source_type': 'social',
                'api_endpoint': 'https://hn.algolia.com/api/v1',
                'rate_limit_per_hour': 1000,
                'enabled': True,
                'timeout': 30,
                'max_retries': 3,
                'retry_delay': 60,
                'feed_url': 'https://hnrss.org/frontpage'
            },
            'gdelt': {
                'source_name': 'GDELT',
                'source_type': 'news',
                'api_endpoint': 'https://api.gdeltproject.org/api/v2/doc/doc',
                'rate_limit_per_hour': 1000,
                'enabled': True,
                'timeout': 30,
                'max_retries': 3,
                'retry_delay': 60
            },
            'arxiv': {
                'source_name': 'arXiv',
                'source_type': 'research',
                'api_endpoint': 'http://export.arxiv.org/api/query',
                'rate_limit_per_hour': 1000,
                'enabled': True,
                'timeout': 60,
                'max_retries': 3,
                'retry_delay': 60,
                'categories': ['cs.AI', 'cs.LG', 'cs.CV', 'cs.CL', 'stat.ML', 'cs.NE', 'cs.RO', 'cs.SD', 'eess.AS', 'eess.IV']
            },
            'huggingface': {
                'source_name': 'HuggingFace',
                'source_type': 'model_hub',
                'api_endpoint': 'https://huggingface.co/api',
                'rate_limit_per_hour': 1000,
                'enabled': True,
                'timeout': 30,
                'max_retries': 3,
                'retry_delay': 60,
                'model_types': ['text-classification', 'text-generation', 'object-detection', 'image-classification', 'audio-classification', 'speech-recognition', 'translation', 'question-answering', 'summarization', 'token-classification']
            },
            'github': {
                'source_name': 'GitHub',
                'source_type': 'code',
                'api_endpoint': 'https://api.github.com',
                'rate_limit_per_hour': 5000,
                'enabled': True,
                'timeout': 30,
                'max_retries': 3,
                'retry_delay': 60,
                'search_queries': ['ai language:python', 'machine-learning language:python', 'deep-learning language:python', 'neural-network language:python', 'llm language:python', 'transformer language:python', 'gpt language:python', 'chatgpt language:python'],
                'repos': [
                    # Core Deep Learning Frameworks
                    'pytorch/pytorch','tensorflow/tensorflow','google/jax','triton-lang/triton','keras-team/keras',
                    # Model Libraries & Hubs
                    'huggingface/transformers','huggingface/diffusers','huggingface/peft','huggingface/accelerate','huggingface/datasets','timdettmers/bitsandbytes',
                    # Training Optimization & Scaling
                    'microsoft/DeepSpeed','NVIDIA/Megatron-LM','EleutherAI/gpt-neox','bigscience-workshop/Megatron-DeepSpeed','facebookresearch/fairscale','google/maxtext',
                    # Inference Engines & Runtimes
                    'NVIDIA/TensorRT','NVIDIA/TensorRT-LLM','microsoft/onnxruntime','onnx/onnx','pytorch/executorch','tensorflow/tflite-support','google/mediapipe',
                    # GPU Kernels & Low-Level Acceleration
                    'NVIDIA/cutlass','NVIDIA/apex','flash-attention/flash-attention','Dao-AILab/flash-attention','google-research/t5x','google-research/scenic',
                    # Quantization & Compression
                    'intel/neural-compressor','mit-han-lab/aimet','google/gemmlowp','nod-ai/SHARK','tensorflow/model-optimization',
                    # Hardware-Specific & Vendor Libraries
                    'NVIDIA/cuda-samples','NVIDIA/nccl','microsoft/DirectML','oneapi-src/oneDNN','amd/rocBLAS','amd/rocML','apple/ml-stable-diffusion','apple/coremltools','google/ai-edge/torch','google/XNNPACK',
                    # Compilers & MLIR Ecosystem
                    'llvm/torch-mlir','nod-ai/IREEMLIR','openxla/xla','google/iree',
                    # On-Device & Edge ML
                    'pytorch/executorch','pytorch/serve','google-coral/edgetpu-compiler','raspberrypi/pico-sdk','tensorflow/tflite-micro',
                    # Research & Experimental
                    'google-research/google-research','google-deepmind/gemma','meta-llama/llama','meta-llama/llama-recipes','karpathy/nanoGPT','karpathy/llama2.c','ggerganov/llama.cpp','ggerganov/whisper.cpp','composable-models/llava','open-mmlab/mmyolo','open-mmlab/mmdetection','open-mmlab/mmsegmentation',
                    # Emerging & Community-Driven
                    'vllm-project/vllm','Tencent/TNN','sgl-project/sglang','guidance-ai/guidance','lucidrains/x-transformers','lucidrains/PaLM-rlhf-pytorch','state-spaces/mamba','NVIDIA/TransformerEngine','pytorch/torchtune','Lightning-AI/lit-gpt','bentoml/OpenLLM','exllama/exllama','artidoro/qlora','modal-labs/llm-finetuning'
                ],
                'github_token': None  # Add token if available
            },
            'google_news': {
                'source_name': 'Google News',
                'source_type': 'news',
                'api_endpoint': 'https://news.google.com/rss',
                'rate_limit_per_hour': 1000,
                'enabled': True,
                'timeout': 30,
                'max_retries': 3,
                'retry_delay': 60,
                'search_terms': ['artificial intelligence', 'machine learning', 'AI breakthrough', 'ChatGPT', 'GPT', 'deep learning', 'neural networks', 'large language models', 'generative AI', 'transformers', 'AI research', 'AI development'],
                'companies': [
                    'NVIDIA','Microsoft','Apple','Amazon','Google','Meta','Broadcom','TSMC','Oracle','Tesla','AMD','Adobe',
                    'Salesforce','IBM','ASML','Intel','Qualcomm','Micron','Applied Materials','Lam Research','ServiceNow',
                    'Palantir','Snowflake','UiPath','C3.ai','Synopsys','Cadence','ARM Holdings','Super Micro Computer','Dell'
                ],
                'ai_keywords': [
                    'artificial intelligence','machine learning','deep learning','neural network','AI','ML','generative AI','LLM',
                    'large language model','transformer','GPU','semiconductor','chip','data center','cloud computing','automation',
                    'computer vision','natural language processing','robotics','reinforcement learning','AI ethics','AI safety',
                    'AI regulation','AI governance','AI policy','AI applications','AI adoption','AI investment','AI startup'
                ]
            },
            'semantic_scholar': {
                'source_name': 'Semantic Scholar',
                'source_type': 'research',
                'api_endpoint': 'https://api.semanticscholar.org/graph/v1',
                'rate_limit_per_hour': 100,
                'enabled': True,
                'timeout': 30,
                'max_retries': 3,
                'retry_delay': 60,
                'search_queries': ['artificial intelligence', 'machine learning', 'deep learning', 'neural networks', 'GPT', 'transformer', 'large language models', 'generative AI', 'reinforcement learning', 'computer vision', 'natural language processing'],
                'api_key': None  # Add API key if available
            }
        }
        
        return default_configs.get(source_type, {
            'source_name': source_type,
            'source_type': 'unknown',
            'enabled': True,
            'timeout': 30,
            'max_retries': 3,
            'retry_delay': 60
        })
    
    def extract_from_source(self, source_type: str, start_date: datetime, 
                           end_date: datetime, **kwargs) -> pd.DataFrame:
        """
        Extract data from a specific source
        
        Args:
            source_type: Type of data source
            start_date: Start date for extraction
            end_date: End date for extraction
            **kwargs: Additional extraction parameters
            
        Returns:
            DataFrame with extracted data
        """
        if source_type not in self.initialized_sources:
            raise ValueError(f"Source {source_type} not initialized")
        
        source = self.initialized_sources[source_type]
        
        try:
            logger.info(f"Extracting data from {source_type} ({start_date.date()} to {end_date.date()})")
            
            # Extract data using the source
            data = source.extract(start_date, end_date, **kwargs)
            
            # Validate extracted data
            if not isinstance(data, pd.DataFrame):
                raise ValueError(f"Source {source_type} returned non-DataFrame data")
            
            # Add extraction metadata
            data['extraction_timestamp'] = datetime.now()
            data['source_type'] = source_type
            data['extraction_date_range'] = f"{start_date.date()}_{end_date.date()}"
            
            logger.info(f"Successfully extracted {len(data)} records from {source_type}")
            return data
            
        except Exception as e:
            logger.error(f"Error extracting from {source_type}: {e}")
            raise
    
    def extract_from_multiple_sources(self, source_types: List[str], start_date: datetime,
                                    end_date: datetime, **kwargs) -> Dict[str, pd.DataFrame]:
        """
        Extract data from multiple sources
        
        Args:
            source_types: List of source types to extract from
            start_date: Start date for extraction
            end_date: End date for extraction
            **kwargs: Additional extraction parameters
            
        Returns:
            Dictionary with source_type -> DataFrame
        """
        results = {}
        
        for source_type in source_types:
            if source_type in self.initialized_sources:
                try:
                    data = self.extract_from_source(source_type, start_date, end_date, **kwargs)
                    results[source_type] = data
                except Exception as e:
                    logger.error(f"Failed to extract from {source_type}: {e}")
                    continue
            else:
                logger.warning(f"Source {source_type} not available for extraction")
        
        return results
    
    def get_extraction_status(self) -> Dict[str, Any]:
        """Get status of all initialized sources"""
        status = {}
        
        for source_type, source in self.initialized_sources.items():
            try:
                status[source_type] = source.get_pipeline_status()
            except Exception as e:
                status[source_type] = {
                    'status': 'error',
                    'error': str(e)
                }
        
        return status
    
    def health_check_all(self) -> Dict[str, Any]:
        """Perform health check on all data sources"""
        health_status = {}
        
        for source_type, source in self.initialized_sources.items():
            try:
                health = source.health_check()
                health_status[source_type] = health
            except Exception as e:
                health_status[source_type] = {
                    'status': 'error',
                    'error': str(e)
                }
        
        return health_status
    
    def cleanup(self):
        """Cleanup all data sources"""
        for source in self.initialized_sources.values():
            try:
                source.cleanup()
            except Exception as e:
                logger.warning(f"Error cleaning up source: {e}")
        
        self.initialized_sources.clear()
        logger.info("Data extractor cleaned up")