FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
RUN groupadd --gid 10001 newsbrief \
    && useradd --uid 10001 --gid 10001 --no-create-home newsbrief \
    && install -d -o newsbrief -g newsbrief -m 0700 /state \
    && install -o newsbrief -g newsbrief -m 0600 /dev/null /state/.volume
RUN pip install --no-cache-dir 'requests>=2.32,<3' tzdata
COPY runtime/prepare_profile.py runtime/setup-profile.py ./
COPY runtime/src/news.py runtime/src/topicbrief_review.py ./
USER newsbrief
CMD ["python", "/app/topicbrief_review.py"]
