"""CLI entry point for running presales estimations."""

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.application.dto.estimation_request import EstimationRequest
from src.application.services.estimation_service import EstimationService
from src.config.container import get_container
from src.core.exceptions import ConfigurationError, OrchestrationError


def setup_argparse() -> argparse.ArgumentParser:
    """Setup argument parser for CLI."""
    parser = argparse.ArgumentParser(
        description="Run presales estimation using multi-agent system",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run estimation with project query
  python scripts/run_estimation.py --query "Healthcare portal modernization"
  
  # Run with custom estimation ID
  python scripts/run_estimation.py --query "E-commerce platform" --id EST-2024-001
  
  # Output to file
  python scripts/run_estimation.py --query "Cloud migration" --output results.json
  
  # Enable debug logging
  python scripts/run_estimation.py --query "AI chatbot" --log-level DEBUG
        """
    )
    
    parser.add_argument(
        "--query",
        "-q",
        required=True,
        help="Project search query for context retrieval"
    )
    
    parser.add_argument(
        "--id",
        "-i",
        dest="estimation_id",
        help="Optional estimation ID (auto-generated if not provided)"
    )
    
    parser.add_argument(
        "--output",
        "-o",
        help="Output file path for JSON results"
    )
    
    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="Logging level"
    )
    
    parser.add_argument(
        "--env-file",
        default=".env",
        help="Path to .env file (default: .env)"
    )
    
    return parser


async def main() -> int:
    """Main CLI entry point."""
    parser = setup_argparse()
    args = parser.parse_args()
    
    # Setup logging
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    )
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("=" * 80)
        logger.info("Multi-Agent Presales Estimation System - POC")
        logger.info("=" * 80)
        
        # Initialize DI container (get_container runs RegistryManager and registers all agents)
        logger.info(f"Loading configuration from: {args.env_file}")
        container = get_container(env_file=args.env_file)
        
        # Create estimation service
        logger.info("Initializing estimation service...")
        service = EstimationService(container)
        
        # Create request
        request = EstimationRequest(
            project_query=args.query,
            estimation_id=args.estimation_id,
        )
        
        logger.info(f"Starting estimation for query: '{request.project_query}'")
        
        # Execute estimation
        response = await service.estimate(request)
        
        # Display results
        logger.info("=" * 80)
        logger.info("ESTIMATION RESULTS")
        logger.info("=" * 80)
        logger.info(f"Estimation ID: {response.estimation_id}")
        logger.info(f"Success: {response.success}")
        logger.info(f"Completion: {response.completion_percentage:.1f}%")
        logger.info(f"Confidence: {response.overall_confidence:.2f}")
        
        if response.missing_sections:
            logger.warning(f"Missing sections: {', '.join(response.missing_sections)}")
        
        if response.error_message:
            logger.error(f"Error: {response.error_message}")
        
        # Display key metrics
        if response.excel_variables:
            logger.info("\nKey Metrics:")
            vars = response.excel_variables
            if "total_effort_hours" in vars:
                logger.info(f"  Total Effort: {vars['total_effort_hours']:.0f} hours")
            if "total_with_contingency" in vars:
                logger.info(f"  With Contingency: {vars['total_with_contingency']:.0f} hours")
            if "project_duration_weeks" in vars:
                logger.info(f"  Duration: {vars['project_duration_weeks']} weeks")
            if "peak_team_size" in vars:
                logger.info(f"  Peak Team Size: {vars['peak_team_size']} people")
            if "estimated_monthly_azure_cost" in vars:
                logger.info(f"  Azure Cost: ${vars['estimated_monthly_azure_cost']:.2f}/month")
        
        # Save output to file if requested
        if args.output:
            output_data = {
                "request": request.model_dump(),
                "response": response.model_dump(),
            }
            
            output_path = Path(args.output)
            output_path.write_text(json.dumps(output_data, indent=2, default=str))
            logger.info(f"\nResults saved to: {output_path}")
        
        logger.info("=" * 80)
        logger.info("Estimation completed successfully" if response.success else "Estimation completed with warnings")
        logger.info("=" * 80)
        
        return 0 if response.success else 1
        
    except ConfigurationError as e:
        logger.error(f"Configuration error: {e}")
        logger.error("Please check your .env file and ensure all required settings are present.")
        return 2
    
    except OrchestrationError as e:
        logger.error(f"Orchestration error: {e}")
        return 3
    
    except KeyboardInterrupt:
        logger.warning("\nEstimation interrupted by user")
        return 130
    
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
