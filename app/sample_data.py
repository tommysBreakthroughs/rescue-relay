"""Fictional demo profiles and seed ledger entries.

No live PetFinder.my data is copied here.  Profiles are synthetic; the model is
trained on the public historical dataset instead.  All payments in the demo are
simulated.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

SAMPLE_PETS = [
    {
        "id": "demo-mochi", "name": "Mochi",
        "pet_type": "cat", "breed_id": 266, "age_months": 4,
        "gender": "female", "health": "healthy", "vaccinated": "yes",
        "dewormed": "yes", "sterilized": "no", "fee": 0,
        "photos": 5, "videos": 1, "state_id": 41401,
        "maturity_size": "small", "fur_length": "short", "quantity": 1,
        "description": "Mochi is a curious four-month-old kitten who loves chasing shadows, purring on laps and meeting new people. She is ready for a patient family who can keep up with her playful streak.",
        "goal_usd": 300, "purpose": "vaccines and spay",
        "organization": "Sunway Paws Rescue (demo)", "cover_emoji": "🐱",
    },
    {
        "id": "demo-biscuit", "name": "Biscuit",
        "pet_type": "dog", "breed_id": 307, "age_months": 96,
        "gender": "male", "health": "minor", "vaccinated": "yes",
        "dewormed": "yes", "sterilized": "yes", "fee": 0,
        "photos": 3, "videos": 0, "state_id": 41326,
        "maturity_size": "medium", "fur_length": "short", "quantity": 1,
        "description": "Biscuit is a gentle eight-year-old mixed-breed boy who still believes every person is a friend. He needs a dental procedure and a soft bed while he recovers.",
        "goal_usd": 500, "purpose": "dental surgery and recovery care",
        "organization": "Harbour Tails (demo)", "cover_emoji": "🐶",
    },
    {
        "id": "demo-sora", "name": "Sora",
        "pet_type": "cat", "breed_id": 292, "age_months": 18,
        "gender": "female", "health": "minor", "vaccinated": "yes",
        "dewormed": "yes", "sterilized": "yes", "fee": 0,
        "photos": 4, "videos": 0, "state_id": 41401,
        "maturity_size": "medium", "fur_length": "short", "quantity": 1,
        "description": "Sora is a chatty Siamese mix who arrived with an eye infection. With a little treatment and a quiet corner, she is already rediscovering her love of feather toys.",
        "goal_usd": 380, "purpose": "eye treatment and medication",
        "organization": "Sunway Paws Rescue (demo)", "cover_emoji": "🐈",
    },
    {
        "id": "demo-pebble", "name": "Pebble",
        "pet_type": "dog", "breed_id": 141, "age_months": 7,
        "gender": "male", "health": "healthy", "vaccinated": "yes",
        "dewormed": "yes", "sterilized": "no", "fee": 0,
        "photos": 6, "videos": 1, "state_id": 41327,
        "maturity_size": "large", "fur_length": "short", "quantity": 1,
        "description": "Pebble is a wiggly Labrador puppy with a very serious enthusiasm for tennis balls. He is looking for an active family and help covering his neuter and first months of food.",
        "goal_usd": 350, "purpose": "neutering and food",
        "organization": "Penang Paws Connect (demo)", "cover_emoji": "🐕",
    },
    {
        "id": "demo-luna", "name": "Luna",
        "pet_type": "cat", "breed_id": 264, "age_months": 36,
        "gender": "female", "health": "healthy", "vaccinated": "yes",
        "dewormed": "yes", "sterilized": "yes", "fee": 0,
        "photos": 4, "videos": 0, "state_id": 41401,
        "maturity_size": "medium", "fur_length": "long", "quantity": 1,
        "description": "Luna is a calm three-year-old long-haired cat who likes sunny windows and quiet company. Her rescue needs help with safe shelter and bedding while they find her a relaxed indoor home.",
        "goal_usd": 250, "purpose": "safe shelter and bedding",
        "organization": "Harbour Tails (demo)", "cover_emoji": "🐱",
    },
    {
        "id": "demo-tiger", "name": "Tiger",
        "pet_type": "dog", "breed_id": 307, "age_months": 60,
        "gender": "male", "health": "unhealthy", "vaccinated": "yes",
        "dewormed": "no", "sterilized": "yes", "fee": 0,
        "photos": 3, "videos": 0, "state_id": 41326,
        "maturity_size": "medium", "fur_length": "short", "quantity": 1,
        "description": "Tiger is a five-year-old mixed-breed dog who was found with a heart condition. He is gentle, house-trained and hoping for a quiet home once his medication stabilises him.",
        "goal_usd": 450, "purpose": "heart medication and check-ups",
        "organization": "Harbour Tails (demo)", "cover_emoji": "🐕‍🦺",
    },
]

SEED_DONATIONS = [
    ("demo-mochi", 25.0, "Aisha", "For Mochi's first vaccinations."),
    ("demo-mochi", 50.0, "Daniel", "A small start for a big purr."),
    ("demo-biscuit", 100.0, "Mei", "Dental care for a very good boy."),
    ("demo-biscuit", 40.0, "Jonas", "Get well soon, Biscuit."),
    ("demo-sora", 30.0, "Priya", "For Sora's eye medicine."),
    ("demo-sora", 25.0, "Tomas", "Wishing you a quick recovery."),
    ("demo-pebble", 75.0, "Hannah", "For the tennis-ball fund."),
    ("demo-pebble", 25.0, "Wei", "Good luck, Pebble!"),
    ("demo-luna", 40.0, "Sofia", "For a cosy window spot."),
    ("demo-tiger", 60.0, "Arjun", "For Tiger's medication."),
    ("demo-tiger", 20.0, "Eva", "Sending love."),
]

SEED_ACTION_COUNTS = {"demo-mochi": 12, "demo-biscuit": 8, "demo-sora": 5, "demo-pebble": 10, "demo-luna": 3, "demo-tiger": 7}

SEED_BLOCKED = {"demo-biscuit": 1, "demo-tiger": 1}

SAMPLE_FORM = {
    "name": "Biscuit", "pet_type": "dog", "breed_id": 307, "age_months": 96,
    "gender": "male", "health": "minor", "vaccinated": "yes", "dewormed": "yes",
    "sterilized": "yes", "fee": 0, "photos": 3, "videos": 0, "state_id": 41326,
    "maturity_size": "medium", "fur_length": "short", "quantity": 1,
    "description": SAMPLE_PETS[1]["description"],
    "goal_usd": 500, "purpose": "dental care",
    "organization": "Harbour Tails (demo)",
}
