"""Utilities for loading and accessing the knowledge pack.

The knowledge pack is stored as a YAML file in the ``data`` directory.  It
contains summarised assessment objectives, band descriptors, technique advice
and citation metadata for each exam board and question type.  This module
provides a simple API to load the YAML and query its contents.
"""
from __future__ import annotations

import os
from typing import Any, Dict

import yaml


def load_rubric(yaml_path: str) -> Dict[str, Any]:
    """Load the YAML knowledge pack from ``yaml_path``.

    Parameters
    ----------
    yaml_path: str
        Path to the ``knowledge_pack.yaml`` file.

    Returns
    -------
    dict
        A nested dictionary representing the assessment criteria for each
        board and question type.
    """
    if not os.path.exists(yaml_path):
        raise FileNotFoundError(f"Knowledge pack not found: {yaml_path}")
    with open(yaml_path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data


def get_board(data: Dict[str, Any], board: str) -> Dict[str, Any]:
    """Retrieve information for a specific exam board.

    Parameters
    ----------
    data: dict
        Parsed knowledge pack.
    board: str
        Name of the exam board (e.g., ``"AQA"``).

    Returns
    -------
    dict
        Sub‑dictionary for the requested board.
    """
    key = board.strip()
    if key not in data:
        raise KeyError(f"Board '{board}' not found in knowledge pack")
    return data[key]


def get_question_type(data: Dict[str, Any], board: str, qtype: str) -> Dict[str, Any]:
    """Retrieve criteria for a specific question type under a board.

    Parameters
    ----------
    data: dict
        Parsed knowledge pack.
    board: str
        Exam board name.
    qtype: str
        Question type key (e.g., ``"Macbeth Extract"`` or ``"Q2"``).

    Returns
    -------
    dict
        Criteria for the requested question type.
    """
    board_data = get_board(data, board)
    for key, value in board_data.items():
        if key.lower() == qtype.lower():
            return value
    raise KeyError(f"Question type '{qtype}' not found under board '{board}'")
