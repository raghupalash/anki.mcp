"""AnkiConnect HTTP client for interfacing with Anki."""

import requests
from typing import List, Optional, Dict, Any


class AnkiConnectClient:
    """Client for communicating with AnkiConnect API."""

    def __init__(self, url: str = "http://localhost:8765"):
        """
        Initialize AnkiConnect client.

        Args:
            url: AnkiConnect endpoint URL
        """
        self.url = url

    def invoke(self, action: str, params: Optional[Dict[str, Any]] = None) -> Any:
        """
        Send request to AnkiConnect.

        Args:
            action: AnkiConnect action name
            params: Action parameters

        Returns:
            Result field from AnkiConnect response

        Raises:
            ConnectionError: If cannot connect to AnkiConnect
            RuntimeError: If AnkiConnect returns an error
        """
        payload = {
            "action": action,
            "version": 6
        }

        if params is not None:
            payload["params"] = params

        try:
            response = requests.post(
                self.url,
                json=payload,
                timeout=10
            )
            response.raise_for_status()
        except requests.exceptions.ConnectionError:
            raise ConnectionError(
                "Could not connect to Anki. Is Anki running with AnkiConnect installed?"
            )
        except requests.exceptions.Timeout:
            raise ConnectionError("Request to AnkiConnect timed out")
        except requests.exceptions.RequestException as e:
            raise ConnectionError(f"HTTP error communicating with AnkiConnect: {e}")

        try:
            data = response.json()
        except ValueError:
            raise RuntimeError("Invalid JSON response from AnkiConnect")

        if "error" not in data or "result" not in data:
            raise RuntimeError("Malformed response from AnkiConnect")

        if data["error"] is not None:
            raise RuntimeError(f"AnkiConnect error: {data['error']}")

        return data["result"]

    def get_deck_names(self) -> List[str]:
        """
        Get all deck names.

        Returns:
            List of deck names

        Raises:
            ConnectionError: If cannot connect to AnkiConnect
            RuntimeError: If AnkiConnect returns an error
        """
        return self.invoke("deckNames")

    def get_cards_in_deck(self, deck_name: str) -> List[Dict[str, Any]]:
        """
        Get all cards in a deck.

        Args:
            deck_name: Name of the deck

        Returns:
            List of dicts with note_id, fields, tags

        Raises:
            ConnectionError: If cannot connect to AnkiConnect
            RuntimeError: If AnkiConnect returns an error
            ValueError: If deck not found
        """
        # First verify deck exists
        deck_names = self.get_deck_names()
        if deck_name not in deck_names:
            raise ValueError(f"Deck '{deck_name}' not found")

        # Find all note IDs in the deck
        query = f"deck:\"{deck_name}\""
        note_ids = self.invoke("findNotes", {"query": query})

        if not note_ids:
            return []

        # Get full note information
        notes_info = self.invoke("notesInfo", {"notes": note_ids})

        # Transform to simplified format
        cards = []
        for note in notes_info:
            cards.append({
                "note_id": note["noteId"],
                "fields": note["fields"],
                "tags": note["tags"]
            })

        return cards

    def create_deck(self, deck_name: str) -> int:
        """
        Create a deck.

        Args:
            deck_name: Name of the deck to create

        Returns:
            Deck ID

        Raises:
            ConnectionError: If cannot connect to AnkiConnect
            RuntimeError: If AnkiConnect returns an error
        """
        return self.invoke("createDeck", {"deck": deck_name})

    def create_card(
        self,
        deck_name: str,
        front: str,
        back: str,
        tags: Optional[List[str]] = None
    ) -> int:
        """
        Create a card in a deck.

        Args:
            deck_name: Name of the deck
            front: Front side of the card (question/prompt)
            back: Back side of the card (answer)
            tags: Optional tags for the card

        Returns:
            Note ID

        Raises:
            ConnectionError: If cannot connect to AnkiConnect
            RuntimeError: If AnkiConnect returns an error (including if deck doesn't exist)
        """
        if tags is None:
            tags = []

        note = {
            "deckName": deck_name,
            "modelName": "Basic",
            "fields": {
                "Front": front,
                "Back": back
            },
            "tags": tags
        }

        return self.invoke("addNote", {"note": note})
