import json
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import (
    Campaign,
    CollectionSlot,
    Collector,
    CommunityPost,
    EducationalArticle,
    Event,
    FacilityWasteCategory,
    KnowledgeDocument,
    MaterialListing,
    NotificationPreference,
    Quiz,
    QuizQuestion,
    RecyclerProfile,
    RecyclingFacility,
    SegregationRule,
    User,
    UserPreference,
    UserProfile,
    UserRole,
    WasteCategory,
    ApplicationSetting,
)
from app.services.rag_service import index_document_chunks


def seed_database(db: Session) -> None:
    if db.query(WasteCategory).count() > 0:
        return

    now = datetime.now(timezone.utc)

    # 1. Waste Categories (Section 6 & 8)
    categories_data = [
        ("wet_waste", "Wet Waste (Organic)", "#16A34A", "Green Bin (Wet Waste)", "leaf",
         "Biodegradable kitchen, food, and garden waste suitable for composting or biomethanation.",
         ["Vegetable peels", "Fruit waste", "Cooked food leftovers", "Tea leaves & coffee grounds", "Garden leaves & flowers"],
         False, True, False, 1),
        ("dry_waste", "Dry Waste (Recyclable)", "#2563EB", "Blue Bin (Dry Waste)", "package",
         "Clean, dry paper, cardboard, plastic packaging, metal cans, and glass bottles.",
         ["Newspapers & magazines", "Cardboard cartons", "PET plastic water bottles", "Aluminium & tin cans", "Glass jars & bottles"],
         True, False, False, 2),
        ("hazardous_household", "Hazardous Household Waste", "#1F2937", "Black / Special Hazardous Bin", "alert-triangle",
         "Household items containing toxic, corrosive, or flammable substances that require special handling.",
         ["Used batteries", "Leftover paint containers", "Household cleaning chemicals", "Expired pesticides", "CFL bulbs & tube lights"],
         False, False, True, 3),
        ("e_waste", "Electronic Waste (E-Waste)", "#7C3AED", "Authorized E-Waste Drop-off", "cpu",
         "Discarded electrical and electronic devices, cables, chargers, and components.",
         ["Mobile phones", "Chargers & adapters", "Laptops & keyboards", "Circuit boards", "Damaged small appliances"],
         True, False, True, 4),
        ("sanitary_waste", "Sanitary Waste", "#DC2626", "Red / Marked Sanitary Bag", "shield-alert",
         "Personal hygiene and absorbent medical items that must be wrapped and marked separately.",
         ["Sanitary pads", "Baby & adult diapers", "Bandages & cotton swabs", "Used masks"],
         False, False, False, 5),
        ("special_waste", "Other & Special Waste", "#D97706", "Dedicated Bulk / Special Pickup", "layers",
         "Construction & demolition debris, textile waste, mixed bulky items, and non-recyclable rejects.",
         ["Bricks, concrete & tile debris", "Torn textiles & footwear", "Multi-layered soiled wrappers", "Broken ceramics"],
         False, False, False, 6),
    ]

    cat_map: dict[str, WasteCategory] = {}
    for slug, name, color, bin_label, icon, desc, examples, rec, comp, haz, order in categories_data:
        cat = WasteCategory(
            slug=slug,
            name=name,
            bin_color=color,
            bin_label=bin_label,
            icon_name=icon,
            description=desc,
            examples_json=json.dumps(examples),
            is_recyclable=rec,
            is_compostable=comp,
            is_hazardous=haz,
            sort_order=order,
        )
        db.add(cat)
        db.flush()
        cat_map[slug] = cat

    # 2. Segregation Rules (SWM Rules 2016)
    rules_data = [
        ("wet_waste", "Keep an uncovered or aerated green bin lined with newspaper (never non-biodegradable plastic liners) for daily kitchen organics.",
         ["Drain excess curry/liquid before binning.", "Remove fruit stickers, rubber bands, and foil.", "Hand over daily to municipal wet waste stream or home composter."],
         "Aerobic home composting, vermicomposting, or municipal biomethanation.",
         ["Do not mix plastic bags or sanitary pads.", "Do not put broken glass or batteries in wet waste."],
         "Under India's Solid Waste Management Rules, 2016, bulk waste generators must compost wet waste on-site where feasible."),
        ("dry_waste", "Collect clean, dry recyclables in a separate blue bin or reusable sack; keep completely free of food moisture.",
         ["Empty and lightly rinse bottles/containers.", "Dry completely before storing.", "Flatten cardboard boxes and bundle newspapers."],
         "Material Recovery Facilities (MRF), registered recyclers, and authorized scrap dealers.",
         ["Do not put food-soiled wet tissues in dry recycling.", "Never mix e-waste or hazardous chemicals with regular dry recyclables."],
         "Clean dry waste retains recycling value and prevents rejection at MRFs."),
        ("hazardous_household", "Store household hazardous items separately in a leak-proof container away from children and heat.",
         ["Keep items in original labelled packaging.", "Do NOT open, crush, or mix chemical containers.", "Wait for designated municipal hazardous collection drives."],
         "Authorized TSDF (Treatment, Storage, and Disposal Facility) or municipal hazardous drop-off.",
         ["Never pour paints, solvents, or medicines down kitchen sinks or storm drains.", "Never dismantle batteries or CFL bulbs."],
         "Hazardous waste must never enter regular municipal landfills."),
        ("e_waste", "Keep discarded electronics dry and intact in a dedicated box until handed over to an authorized collector.",
         ["Back up and factory-reset phones/computers.", "Keep batteries inside devices; do not break screens.", "Request a pickup or use an authorized e-waste collection point."],
         "CPCB/SPCB-authorized e-waste dismantling and precious metal recovery.",
         ["Never burn wires or circuit boards to extract copper.", "Do not discard electronics in wet or regular dry bins."],
         "Governed by E-Waste (Management) Rules, 2022 across India."),
        ("sanitary_waste", "Wrap every sanitary item securely in newspaper or biodegradable pouch and mark with a clear red dot/cross.",
         ["Wrap tightly in old newspaper or paper pouch.", "Place in a separate domestic sanitary/reject bin.", "Hand over separately during municipal doorstep pickup."],
         "Authorized biomedical/sanitary incineration or designated municipal processing.",
         ["Never flush pads or diapers down toilets.", "Never mix unwrapped sanitary waste with dry recyclables."],
         "Mandatory wrapping and marking protects sanitation workers under SWM Rules, 2016."),
        ("special_waste", "Keep construction debris and bulky items separate from daily household waste; store neatly within premises until pickup.",
         ["Separate clean bricks/concrete from plastic or wood.", "Book an authorized C&D debris collection slot.", "Donate wearable clothes separately from torn textiles."],
         "C&D waste recycling plants (recycled aggregates) and textile upcycling units.",
         ["Never dump rubble on footpaths, storm drains, or vacant lots.", "Avoid open burning of any textile or mixed waste."],
         "Open waste burning is prohibited under NGT orders and municipal bye-laws."),
    ]
    for slug, method, prep, treat, avoid, note in rules_data:
        db.add(
            SegregationRule(
                category_id=cat_map[slug].id,
                region="India (SWM Rules 2016)",
                segregation_method=method,
                preparation_steps_json=json.dumps(prep),
                treatment_options=treat,
                avoid_actions_json=json.dumps(avoid),
                local_rule_note=note,
                is_verified=True,
                source_reference="MoEFCC Solid Waste Management Rules, 2016 / CPCB Guidance",
            )
        )

    # 3. Knowledge Documents for RAG
    docs = [
        KnowledgeDocument(
            title="Solid Waste Management Rules, 2016 — Source Segregation Duties",
            publisher="Ministry of Environment, Forest and Climate Change (MoEFCC), Government of India",
            source_url="https://cpcb.nic.in/rules/",
            publication_date="2016-04-08",
            last_checked_date="2026-01-15",
            applicable_region="India",
            waste_category="general",
            verification_status="verified_reference",
            raw_text=(
                "Every waste generator in India is required under the Solid Waste Management Rules, 2016 to segregate "
                "waste at source into three primary streams: bio-degradable (wet waste), non-biodegradable (dry waste), "
                "and domestic hazardous waste. Sanitary waste such as diapers and sanitary napkins must be wrapped securely "
                "in pouches provided by manufacturers or suitable wrapping material and placed in the bin meant for dry or "
                "domestic hazardous waste as directed by the urban local body. Open burning of solid waste on land or in "
                "drains is strictly prohibited."
            ),
        ),
        KnowledgeDocument(
            title="E-Waste (Management) Rules, 2022 — Consumer Responsibilities",
            publisher="Central Pollution Control Board (CPCB)",
            source_url="https://cpcb.nic.in/e-waste/",
            publication_date="2022-11-02",
            last_checked_date="2026-01-15",
            applicable_region="India",
            waste_category="e_waste",
            verification_status="verified_reference",
            raw_text=(
                "Consumers and bulk consumers of electrical and electronic equipment must ensure that end-of-life electronics "
                "are channelized only through authorized collection centres, registered recyclers, or manufacturer take-back "
                "programs under Extended Producer Responsibility (EPR). Devices should not be mixed with municipal solid waste "
                "and must never be dismantled or burned informally due to heavy metals like lead, mercury, and cadmium."
            ),
        ),
        KnowledgeDocument(
            title="Plastic Waste Management & Dry Waste Preparation Guidance",
            publisher="Central Pollution Control Board (CPCB)",
            source_url="https://cpcb.nic.in/plastic-waste/",
            publication_date="2022-07-01",
            last_checked_date="2026-01-15",
            applicable_region="India",
            waste_category="dry_waste",
            verification_status="verified_reference",
            raw_text=(
                "Clean, dry plastics such as PET water bottles, HDPE containers, and rigid packaging should be emptied, "
                "lightly rinsed if soiled with food, dried, and kept separate from wet organic waste so they can be "
                "recovered at Material Recovery Facilities. Single-use plastic items banned under national notifications "
                "should be avoided in favor of reusable cloth bags, steel bottles, and glass containers."
            ),
        ),
        KnowledgeDocument(
            title="Home & Apartment Aerobic Composting Best Practices",
            publisher="Swachh Bharat Mission Urban / Municipal Guidance",
            source_url="https://sbmurban.org/",
            publication_date="2023-05-10",
            last_checked_date="2026-01-15",
            applicable_region="India (Urban Local Bodies)",
            waste_category="wet_waste",
            verification_status="verified_reference",
            raw_text=(
                "Kitchen wet waste including fruit peels, vegetable scraps, and tea leaves can be converted into nutrient-rich "
                "compost in 45 to 60 days using an aerated bin. Balance green nitrogen-rich kitchen scraps with brown "
                "carbon-rich dry leaves, shredded cardboard, or cocopeat to prevent odor and excess moisture. Do not add "
                "plastics, metals, or chemical cleaners into compost bins."
            ),
        ),
    ]
    for doc in docs:
        db.add(doc)
        db.flush()
        index_document_chunks(db, doc)

    # 4. Demo Accounts for all Roles (Argon2 hashed)
    demo_users = [
        ("citizen@wastewise.in", "Aarav Sharma", "citizen", "Bengaluru", "Karnataka", "560001", "Indiranagar Zone"),
        ("collector@wastewise.in", "Ramesh Kumar", "collector", "Bengaluru", "Karnataka", "560038", "Indiranagar Zone"),
        ("recycler@wastewise.in", "GreenCycle Recyclers", "recycler", "Bengaluru", "Karnataka", "560048", "Mahadevapura Zone"),
        ("business@wastewise.in", "EcoHeights Residency", "business", "Bengaluru", "Karnataka", "560034", "Koramangala Zone"),
        ("municipal@wastewise.in", "BBMP Ward Officer", "municipal", "Bengaluru", "Karnataka", "560001", "Central Zone"),
        ("admin@wastewise.in", "WasteWise Platform Admin", "admin", "Bengaluru", "Karnataka", "560001", "HQ"),
    ]
    created_users: dict[str, User] = {}
    for email, name, role, city, state, pin, zone in demo_users:
        u = User(
            email=email,
            password_hash=hash_password("WasteWise@2026"),
            full_name=name,
            is_active=True,
            is_verified=True,
            dpdp_consent_given=True,
            dpdp_consent_at=now,
        )
        db.add(u)
        db.flush()
        db.add(UserRole(user_id=u.id, role_name=role, assigned_zone=zone))
        db.add(UserProfile(user_id=u.id, city=city, state=state, pin_code=pin, ward_or_zone=zone))
        db.add(UserPreference(user_id=u.id, preferred_language="en", location_consent=False))
        db.add(NotificationPreference(user_id=u.id))
        created_users[role] = u

    db.add(
        Collector(
            user_id=created_users["collector"].id,
            employee_code="WW-COL-101",
            vehicle_number="KA-01-WW-4021",
            assigned_zone="Indiranagar Zone",
            city="Bengaluru",
            is_available=True,
            verified=True,
        )
    )
    db.add(
        RecyclerProfile(
            user_id=created_users["recycler"].id,
            business_name="GreenCycle Authorized Recyclers Pvt Ltd",
            registration_number="KSPCB-DEMO-2026-09",
            city="Bengaluru",
            pin_code="560048",
            accepted_materials_json=json.dumps(["Plastic bottles", "Cardboard", "Newspapers", "Metal scrap", "E-waste"]),
            service_radius_km=20.0,
            is_verified=True,
            verification_notes="Sample verified recycler profile for platform demonstration.",
        )
    )

    # 5. Sample Recycling Facilities (Explicitly labelled sample_reference, NO fabricated phone/email)
    sample_facilities = [
        ("Indiranagar Dry Waste Collection Centre (Sample)", "municipal_centre",
         "100 Feet Road, Indiranagar, Bengaluru (Sample Reference Location)", "Bengaluru", "Karnataka", "560038",
         12.9784, 77.6408, ["dry_waste"], "08:00 AM - 02:00 PM (Mon-Sat)", "Sample Reference Dataset — Verify with BBMP"),
        ("Koramangala Authorized E-Waste Drop-off (Sample)", "e_waste_point",
         "80 Feet Road, Koramangala 4th Block, Bengaluru (Sample Reference Location)", "Bengaluru", "Karnataka", "560034",
         12.9352, 77.6245, ["e_waste", "hazardous_household"], "10:00 AM - 06:00 PM (Tue-Sun)", "Sample Reference Dataset — Verify with KSPCB"),
        ("Bengaluru Community Composting Park (Sample)", "composting_facility",
         "Jayanagar 3rd Block, Bengaluru (Sample Reference Location)", "Bengaluru", "Karnataka", "560011",
         12.9299, 77.5824, ["wet_waste"], "07:00 AM - 01:00 PM (Daily)", "Sample Reference Dataset — Verify Locally"),
        ("Mumbai Bandra MRF & Recycling Hub (Sample)", "mrf",
         "Bandra West, Mumbai, Maharashtra (Sample Reference Location)", "Mumbai", "Maharashtra", "400050",
         19.0596, 72.8295, ["dry_waste", "e_waste"], "09:00 AM - 05:00 PM (Mon-Sat)", "Sample Reference Dataset — Verify with BMC"),
        ("Delhi Okhla Authorized E-Waste Facility (Sample)", "e_waste_point",
         "Okhla Industrial Area Phase II, New Delhi (Sample Reference Location)", "New Delhi", "Delhi", "110020",
         28.5355, 77.2732, ["e_waste"], "09:30 AM - 05:30 PM (Mon-Fri)", "Sample Reference Dataset — Verify with DPCC"),
        ("Chennai Adyar Material Recovery Point (Sample)", "recycling_centre",
         "Adyar, Chennai, Tamil Nadu (Sample Reference Location)", "Chennai", "Tamil Nadu", "600020",
         13.0012, 80.2565, ["dry_waste", "special_waste"], "08:30 AM - 04:30 PM (Mon-Sat)", "Sample Reference Dataset — Verify with GCC"),
    ]
    for name, ftype, addr, city, state, pin, lat, lng, cats, hours, src in sample_facilities:
        fac = RecyclingFacility(
            name=name,
            facility_type=ftype,
            address=addr,
            city=city,
            state=state,
            pin_code=pin,
            latitude=lat,
            longitude=lng,
            contact_phone=None,
            contact_email=None,
            operating_hours=hours,
            source=src,
            verification_status="sample_reference",
            last_verified_date=None,
            is_sample=True,
        )
        db.add(fac)
        db.flush()
        for c in cats:
            db.add(FacilityWasteCategory(facility_id=fac.id, category_slug=c))

    # 6. Collection Slots (Configured Provider Slots, marked is_sample=True)
    for day_offset in range(1, 5):
        slot_date = (now + timedelta(days=day_offset)).strftime("%Y-%m-%d")
        db.add(
            CollectionSlot(
                provider_name="WasteWise Municipal Partner (Sample Slot)",
                zone="Indiranagar Zone",
                city="Bengaluru",
                slot_date=slot_date,
                time_window="08:00 AM - 11:00 AM",
                supported_categories_json=json.dumps(["Household dry waste", "Recyclable materials", "Garden waste"]),
                capacity=15,
                booked_count=0,
                is_active=True,
                is_sample=True,
            )
        )
        db.add(
            CollectionSlot(
                provider_name="Authorized E-Waste & Bulk Collector (Sample Slot)",
                zone="Koramangala Zone",
                city="Bengaluru",
                slot_date=slot_date,
                time_window="02:00 PM - 05:00 PM",
                supported_categories_json=json.dumps(["E-waste", "Bulky household waste", "Construction debris", "Recyclable materials"]),
                capacity=10,
                booked_count=0,
                is_active=True,
                is_sample=True,
            )
        )

    # 7. Educational Articles & Interactive Quizzes
    articles = [
        ("reduce-reuse-recycle-india", "The 3Rs in Daily Indian Households: Practical Guide", "Reduce, Reuse and Recycle",
         "Simple steps to cut single-use packaging and maximize dry waste recovery.",
         "### Why Source Reduction Comes First\nBefore recycling, reducing single-use packaging saves energy and keeps local landfills uncluttered.\n\n1. Carry a cloth bag for groceries.\n2. Choose refill packs or glass jars.\n3. Rinse and dry clean recyclables before placing them in the Blue Bin.",
         ["Carry reusable bags and steel water bottles.", "Keep a separate dry-waste sack for clean cardboard and PET.", "Avoid mixing food liquids with paper."],
         "all", 4),
        ("home-composting-beginners", "Home Composting for Kitchen Wet Waste", "Composting",
         "Turn vegetable peels and food scraps into rich garden compost without odor.",
         "### Balancing Greens and Browns\nHealthy compost needs roughly equal parts nitrogen-rich **greens** (vegetable peels, fruit scraps) and carbon-rich **browns** (dry leaves, shredded cardboard, cocopeat).\n\nKeep the pile moist like a wrung-out sponge and aerate twice a week.",
         ["Line your bin bottom with dry leaves or cocopeat.", "Chop large peels into smaller pieces.", "Never add plastic, metal, or chemical cleaners."],
         "all", 5),
        ("e-waste-safe-disposal", "Safe E-Waste Disposal & Data Hygiene", "E-Waste",
         "How to prepare old phones, chargers, and laptops before authorized recycling.",
         "### Protect Your Data and the Environment\nElectronics contain valuable copper and gold alongside toxic lead and mercury. Never throw chargers or phones into household bins.\n\nBack up data, perform a factory reset, and use an authorized e-waste drop-off point.",
         ["Back up and wipe personal data.", "Keep batteries intact inside devices.", "Use authorized e-waste collection drives."],
         "all", 4),
        ("kids-bin-heroes", "Bin Heroes: Waste Sorting Adventure for Kids", "Waste Segregation",
         "An easy visual guide helping children match everyday items to Green, Blue, and Red/Black bins.",
         "### Meet the Three Bin Heroes\n- **Green Bin:** Banana peels, apple cores, and fallen leaves!\n- **Blue Bin:** Clean juice cartons, newspapers, and empty plastic bottles!\n- **Special Care (Ask an Adult):** Old batteries, broken electronics, and bandages.",
         ["Always ask an adult before touching batteries or glass.", "Rinse empty juice boxes before recycling."],
         "kids", 3),
    ]
    for slug, title, topic, summary, md, steps, aud, mins in articles:
        db.add(
            EducationalArticle(
                slug=slug,
                title=title,
                topic=topic,
                summary=summary,
                content_markdown=md,
                practical_steps_json=json.dumps(steps),
                language="en",
                audience=aud,
                reading_minutes=mins,
                source_reference="WasteWise Educational Curriculum (Aligned with MoEFCC SWM Rules 2016)",
            )
        )

    quiz_beginner = Quiz(
        slug="which-bin-beginner",
        title="Which Bin Should This Item Go Into?",
        description="Interactive everyday waste sorting quiz for households and children.",
        difficulty="beginner",
        audience="all",
        language="en",
    )
    db.add(quiz_beginner)
    db.flush()

    questions = [
        ("Banana peels and leftover vegetable scraps", "image_mcq", "Fresh kitchen vegetable & fruit peels",
         ["Green Bin (Wet Waste)", "Blue Bin (Dry Waste)", "Authorized E-Waste Drop-off", "Red Sanitary Bag"], 0,
         "Vegetable and fruit peels are biodegradable wet organic waste and belong in the Green Bin for composting."),
        ("A clean, empty and rinsed PET plastic water bottle", "image_mcq", "Clear empty plastic water bottle",
         ["Green Bin (Wet Waste)", "Blue Bin (Dry Waste)", "Black Hazardous Bin", "Flush / Drain"], 1,
         "Clean, dry PET plastic bottles go into the Blue Dry Waste bin so they can be recycled."),
        ("An old AA battery from a TV remote", "mcq", None,
         ["Blue Bin (Dry Waste)", "Green Bin (Wet Waste)", "Household Hazardous Collection", "Compost Pit"], 2,
         "Batteries contain heavy metals and corrosive electrolytes. Keep them intact and hand over at hazardous collection points."),
        ("A broken mobile phone charger and USB cable", "mcq", None,
         ["Authorized E-Waste Collection", "Green Wet Waste Bin", "Red Sanitary Bin", "Open Trash Burning"], 0,
         "Chargers and cables are electronic waste (e-waste) and must go to an authorized e-waste recycler."),
        ("Used sanitary pad or baby diaper", "mcq", None,
         ["Blue Dry Recyclables", "Wrap securely in paper, mark clearly, and put in Sanitary/Reject stream", "Green Compost Bin", "Flush down toilet"], 1,
         "Under SWM Rules 2016, sanitary waste must be wrapped securely in newspaper/pouch and marked for safe disposal."),
    ]
    for prompt, qtype, hint, opts, corr, exp in questions:
        db.add(
            QuizQuestion(
                quiz_id=quiz_beginner.id,
                prompt=prompt,
                question_type=qtype,
                image_hint=hint,
                options_json=json.dumps(opts),
                correct_option_index=corr,
                explanation=exp,
                difficulty="beginner",
            )
        )

    # 8. Sample Community Campaigns, Events, and Posts
    camp = Campaign(
        title="Zero-Waste Neighbourhood Drive (Sample)",
        campaign_type="apartment_drive",
        description="Sample community campaign encouraging 100% three-way source segregation across apartment blocks.",
        city="Bengaluru",
        organizer_user_id=created_users["citizen"].id,
        organizer_name="Indiranagar Eco Volunteers (Sample)",
        status="active",
        is_sample=True,
    )
    db.add(camp)
    db.flush()

    db.add_all([
        Event(
            campaign_id=camp.id,
            title="Weekend E-Waste & Dry Waste Collection Drive (Sample)",
            description="Bring clean dry recyclables and old electronics for authorized collection.",
            event_date=(now + timedelta(days=6)).strftime("%Y-%m-%d"),
            event_time="09:00 AM - 12:30 PM",
            location="Indiranagar Community Park Gate (Sample Location)",
            city="Bengaluru",
            organizer_user_id=created_users["citizen"].id,
            organizer_name="Indiranagar Eco Volunteers",
            max_volunteers=60,
            status="upcoming",
            is_sample=True,
        ),
        Event(
            campaign_id=camp.id,
            title="Plastic-Free Market Awareness Walk (Sample)",
            description="Distribute cloth bags and educate shoppers on single-use plastic alternatives.",
            event_date=(now + timedelta(days=12)).strftime("%Y-%m-%d"),
            event_time="08:00 AM - 10:30 AM",
            location="Koramangala BDA Complex (Sample Location)",
            city="Bengaluru",
            organizer_user_id=created_users["citizen"].id,
            organizer_name="Green Bengaluru Collective",
            max_volunteers=40,
            status="upcoming",
            is_sample=True,
        ),
    ])

    db.add(
        CommunityPost(
            author_user_id=created_users["citizen"].id,
            author_name="Aarav Sharma",
            title="Tip: Keep a small dry-waste cardboard box near your kitchen",
            content="Rinsing milk pouches and letting them dry on a rack overnight keeps our Blue Bin odor-free and 100% recyclable.",
            post_type="tip",
            city="Bengaluru",
            moderation_status="approved",
            is_sample=True,
        )
    )

    # 9. Sample Marketplace Listing (Clearly marked is_sample=True, no guaranteed prices)
    db.add(
        MaterialListing(
            seller_user_id=created_users["business"].id,
            material_category="Cardboard",
            title="Bundled Clean Corrugated Cardboard Boxes (Sample Listing)",
            description="Dry, flattened corrugated boxes from apartment deliveries. Pickup preferred from basement sorting room.",
            estimated_quantity_kg=45.0,
            pickup_or_delivery="pickup",
            general_location="Koramangala 4th Block",
            city="Bengaluru",
            asking_price_inr=None,
            status="available",
            is_sample=True,
        )
    )

    # 10. System Settings
    db.add(
        ApplicationSetting(
            key="marketplace_payments",
            value_json=json.dumps({"enabled": False, "reason": "Payment provider and legal KYC configuration pending."}),
            description="Controls optional marketplace online payment processing.",
        )
    )

    db.commit()
