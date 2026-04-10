# train_t5_invoice_parser.py
import json
import random
import os
from pathlib import Path
from typing import Dict

import evaluate
import datasets
from datasets import Dataset, DatasetDict
from transformers import (
    AutoTokenizer,
    T5ForConditionalGeneration,
    DataCollatorForSeq2Seq,
    Seq2SeqTrainer,
    Seq2SeqTrainingArguments,
)

# ------------- CONFIG -------------
DATA_PATH = "data.json"     # your uploaded file
MODEL_NAME = "t5-small"
OUTPUT_DIR = "./t5_invoice_model"
MAX_INPUT_LENGTH = 1024
MAX_TARGET_LENGTH = 512
SEED = 42
BATCH_SIZE = 4        # reduce if you have low GPU memory
NUM_EPOCHS = 6
LEARNING_RATE = 5e-5
# -----------------------------------

random.seed(SEED)

def load_and_prepare(path: str):
    with open(path, "r", encoding="utf-8") as f:
        raw = json.load(f)

    examples = []
    for item in raw:
        inp = item.get("input_text", "").strip()
        out_dict = item.get("output", {})

        # Convert output dict to compact JSON string (consistently ordered keys)
        # We can pretty much keep the same keys, ensure deterministic ordering for training
        # but we will just dump with separators to be compact.
        out_str = json.dumps(out_dict, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        if inp and out_str:
            examples.append({"input_text": inp, "target_text": out_str})

    # Shuffle and split
    random.shuffle(examples)
    n = len(examples)
    train_end = int(0.8 * n)
    val_end = int(0.9 * n)

    train = examples[:train_end]
    val = examples[train_end:val_end]
    test = examples[val_end:]

    print(f"Loaded {n} examples -> train {len(train)}, val {len(val)}, test {len(test)}")
    return DatasetDict({
        "train": Dataset.from_list(train),
        "validation": Dataset.from_list(val),
        "test": Dataset.from_list(test),
    })


def preprocess(datasets: DatasetDict, tokenizer):
    def preprocess_batch(batch):
        inputs = [x for x in batch["input_text"]]
        targets = [x for x in batch["target_text"]]

        model_inputs = tokenizer(inputs, max_length=MAX_INPUT_LENGTH, truncation=True, padding="max_length")

        # Tokenize targets (labels)
        with tokenizer.as_target_tokenizer():
            labels = tokenizer(targets, max_length=MAX_TARGET_LENGTH, truncation=True, padding="max_length")

        model_inputs["labels"] = labels["input_ids"]
        return model_inputs

    tokenized = datasets.map(preprocess_batch, batched=True, remove_columns=datasets["train"].column_names)
    return tokenized


def main():
    # Load dataset
    ds = load_and_prepare(DATA_PATH)

    # tokenizer + model
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = T5ForConditionalGeneration.from_pretrained(MODEL_NAME)

    # Preprocess
    tokenized = preprocess(ds, tokenizer)

    # Data collator
    data_collator = DataCollatorForSeq2Seq(tokenizer, model=model, padding="longest")

    # Metrics (we'll use simple exact match accuracy and sacrebleu for sequence similarity)
    rouge = evaluate.load("rouge")
    bleu = evaluate.load("sacrebleu")

    def compute_metrics(eval_preds):
        preds, labels = eval_preds
        decoded_preds = tokenizer.batch_decode(preds, skip_special_tokens=True)
        # decode labels (replace -100)
        decoded_labels = tokenizer.batch_decode(labels, skip_special_tokens=True)

        # compute rouge for string similarity
        r = rouge.compute(predictions=decoded_preds, references=decoded_labels)
        # compute exact-match percentage (very strict)
        exact = sum(1 for p, g in zip(decoded_preds, decoded_labels) if p.strip() == g.strip()) / max(1, len(decoded_preds))

        # attempt BLEU
        try:
            bleu_res = bleu.compute(predictions=decoded_preds, references=[[g] for g in decoded_labels])
            bleu_score = bleu_res["score"]
        except Exception:
            bleu_score = 0.0

        return {
            "rouge1": r["rouge1"],
            "rougeL": r["rougeL"],
            "bleu": bleu_score,
            "exact_match": exact,
        }

    # Training arguments
    training_args = Seq2SeqTrainingArguments(
        output_dir=OUTPUT_DIR,
        overwrite_output_dir=True,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=BATCH_SIZE,
        predict_with_generate=True,
        do_train=True,
        do_eval=True,
        num_train_epochs=NUM_EPOCHS,
        logging_steps=20,
        eval_strategy="epoch",
        save_strategy="epoch",
        learning_rate=LEARNING_RATE,
        weight_decay=0.01,
        save_total_limit=3,
        fp16=False,            # set True if you have GPU and mixed precision support
        push_to_hub=False,
    )

    trainer = Seq2SeqTrainer(
        model=model,
        args=training_args,
        train_dataset=tokenized["train"],
        eval_dataset=tokenized["validation"],
        tokenizer=tokenizer,
        data_collator=data_collator,
        compute_metrics=compute_metrics,
    )

    # Train
    trainer.train()

    # Save final model & tokenizer
    trainer.save_model(OUTPUT_DIR)
    tokenizer.save_pretrained(OUTPUT_DIR)
    print(f"Model saved to {OUTPUT_DIR}")

    # Evaluate on test set
    print("Evaluating on test set...")
    metrics = trainer.evaluate(tokenized["test"])
    print("Test metrics:", metrics)

    # Show some inference examples
    print("\n=== Inference examples ===")
    for ex in ds["test"].select(range(min(5, len(ds["test"])))):
        inp = ex["input_text"]
        print("\n--- INPUT (truncated) ---\n", inp[:400])
        # generation
        inputs = tokenizer(inp, return_tensors="pt", truncation=True, max_length=MAX_INPUT_LENGTH)
        generated = model.generate(**inputs, max_length=MAX_TARGET_LENGTH, num_beams=4, early_stopping=True)
        out = tokenizer.decode(generated[0], skip_special_tokens=True)
        print("\n--- GENERATED JSON ---\n", out)
        # try to pretty print json
        try:
            parsed = json.loads(out)
            print("\n--- AS DICT ---\n", json.dumps(parsed, indent=2, ensure_ascii=False))
        except Exception as e:
            print("Could not parse as JSON:", e)

if __name__ == "__main__":
    main()
