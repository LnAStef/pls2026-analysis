FROM continuumio/miniconda3:24.9.2-0
WORKDIR /project
ENV PYTHONHASHSEED=0
# Dependencies first: this layer is rebuilt only when environment.yml changes
COPY environment.yml .
RUN conda env create -f environment.yml && conda clean --all --yes
# Then the code, which changes on every commit
COPY src/ src/
COPY config/ config/
COPY scripts/ scripts/
COPY pyproject.toml ./
#COPY data/ data/
# Install your own package, so imports inside the image work as they do outside
RUN conda run -n pls2026 pip install --no-deps -e .
ENTRYPOINT ["conda", "run", "--no-capture-output", "-n", "pls2026", "python", "scripts/run_analysis.py"]
