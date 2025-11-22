#!/bin/bash
set -e

# Configure environment based on parameters
if [ "$ENABLE_GPU" = "false" ]; then
  export CUDA_VISIBLE_DEVICES=""
  echo "Running in CPU mode"
else
  echo "Running with GPU support"
fi

# Create directories if they don't exist
mkdir -p /data/input /data/output

# Process command line arguments
if [ "$1" = "serve" ]; then
  # Start a simple API server (could be implemented with Flask/FastAPI)
  echo "Starting API server mode"
  python -m http.server 8000
elif [ "$1" = "batch" ]; then
  # Run batch processing
  echo "Running batch processing mode"
  python main.py --mode batch --input /data/input --output /data/output --optimize
elif [ "$1" = "evaluate" ]; then
  # Run evaluation
  echo "Running evaluation mode"
  python main.py --mode evaluate --input /data/input --output /data/output --gt /data/ground_truth --optimize
else
  # Default: run the command passed to docker run
  exec "$@"
fi