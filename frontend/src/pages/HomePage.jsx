import React from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowDown,
  ArrowRight,
  BookOpen,
  Camera,
  Compass,
  Film,
  Globe2,
  NotebookPen,
} from "lucide-react";
import MarinePhoto from "../components/MarinePhoto";

const PHOTOS = {
  whale:
    "https://upload.wikimedia.org/wikipedia/commons/e/e6/HIHWNMS_Humpback_Whale_Underwater_%2849530678743%29.jpg",
  turtle:
    "https://upload.wikimedia.org/wikipedia/commons/6/6e/Chelonia_mydas_is_going_for_the_air_edit.jpg",
  reef:
    "https://upload.wikimedia.org/wikipedia/commons/8/8d/NOAA_divers_coral_reef_Pagan_2022.png",
  jellyfish:
    "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c1/Jellyfish-_2016_Deepwater_Exploration_of_the_Marianas.webm/1920px-Jellyfish-_2016_Deepwater_Exploration_of_the_Marianas.webm.jpg",
  deepSea:
    "https://upload.wikimedia.org/wikipedia/commons/3/39/Expl2140_%289664132717%29.jpg",
};

const fadeUp = {
  initial: { opacity: 0, y: 22 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, amount: 0.18 },
  transition: { duration: 0.65, ease: "easeOut" },
};

function EditorialLink({ to, children, light = false }) {
  return (
    <Link
      to={to}
      className={`editorial-link ${light ? "editorial-link-light" : ""}`}
    >
      {children}
      <ArrowRight className="h-4 w-4" aria-hidden="true" />
    </Link>
  );
}

export default function HomePage() {
  return (
    <div className="ocean-home relative z-10">
      <section className="home-hero relative isolate flex min-h-[calc(100svh-76px)] items-end overflow-hidden">
        <MarinePhoto
          src={PHOTOS.whale}
          alt="Humpback whale gliding through clear Pacific water"
          attribution="Ed Lyman / NOAA · CC BY 2.0"
          attributionUrl="https://commons.wikimedia.org/wiki/File:HIHWNMS_Humpback_Whale_Underwater_(49530678743).jpg"
          aspectClass="absolute inset-0 h-full"
          className="h-full w-full"
          loading="eager"
          fetchPriority="high"
        />
        <div className="home-hero-shade absolute inset-0" aria-hidden="true" />
        <div className="home-hero-copy relative z-10 mx-auto w-full max-w-[1480px] px-6 pb-20 pt-24 sm:px-10 lg:px-20 lg:pb-28">
          <motion.div
            initial={{ opacity: 0, y: 24 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.9, ease: "easeOut" }}
            className="max-w-3xl"
          >
            <p className="home-kicker">
              <Compass className="h-4 w-4" aria-hidden="true" />
              A field guide to the living ocean
            </p>
            <h1 className="mt-5 max-w-3xl font-serif text-6xl font-medium leading-[0.94] tracking-tight text-white sm:text-7xl lg:text-[6.5rem]">
              Explore the
              <br />
              world beneath.
            </h1>
            <p className="mt-6 max-w-lg text-base leading-relaxed text-white/90 sm:text-lg">
              Follow remarkable marine life from a single image to a world of
              scientific discovery.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-5">
              <Link to="/photo-explorer" className="home-primary-link">
                <Camera className="h-4 w-4" aria-hidden="true" />
                Begin an expedition
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <Link to="/encyclopedia" className="home-secondary-link">
                Meet the ocean’s life
              </Link>
            </div>
          </motion.div>
        </div>
        <a href="#first-descent" className="home-scroll-cue" aria-label="Scroll to explore">
          <span>Descend</span>
          <ArrowDown className="h-4 w-4" aria-hidden="true" />
        </a>
        <p className="home-image-note" aria-hidden="true">Hawaiian Islands · North Pacific</p>
      </section>

      <section id="first-descent" className="home-opening section-current">
        <div className="home-opening-copy">
          <motion.div {...fadeUp}>
            <p className="home-section-kicker">The ocean is not a blank blue</p>
            <h2 className="editorial-heading">
              It is a world
              <br />
              <em>full of lives.</em>
            </h2>
            <p className="editorial-deck">
              Every expedition begins with looking closer. OceanSearch brings
              together your photographs, marine-life models and trusted ocean
              records—so a fleeting encounter can become a lasting observation.
            </p>
          </motion.div>
        </div>
        <motion.figure {...fadeUp} className="home-opening-image">
          <MarinePhoto
            src={PHOTOS.deepSea}
            alt="Deep-sea coral supporting basket stars, anemones and other benthic animals"
            attribution="NOAA Photo Library · Public domain"
            attributionUrl="https://commons.wikimedia.org/wiki/File:Expl2140_(9664132717).jpg"
            aspectClass="aspect-[4/5]"
            className="h-full"
          />
          <figcaption className="editorial-image-caption">
            A living deep-sea garden · Bahamas
          </figcaption>
        </motion.figure>
        <div className="home-opening-index" aria-hidden="true">01 / 04</div>
      </section>

      <section className="home-story home-story-motion">
        <MarinePhoto
          src={PHOTOS.jellyfish}
          alt="A Crossota deep-sea jellyfish drifting in the Mariana Trench"
          attribution="NOAA Office of Ocean Exploration · Public domain"
          attributionUrl="https://commons.wikimedia.org/wiki/File:Jellyfish-_2016_Deepwater_Exploration_of_the_Marianas.webm"
          aspectClass="absolute inset-0 h-full"
          className="absolute inset-0 h-full w-full"
        />
        <div className="home-story-shade" aria-hidden="true" />
        <motion.div {...fadeUp} className="home-story-copy">
          <p className="home-section-kicker">02 · The moving ocean</p>
          <h2 className="editorial-heading text-white">
            Follow a moment
            <br />
            <em>through the blue.</em>
          </h2>
          <p className="mt-5 max-w-md text-base leading-relaxed text-white/85">
            Trace detections across a dive, revisit key frames, and keep each
            observation anchored to its moment in time.
          </p>
          <EditorialLink to="/video-explorer" light>
            Enter Video Explorer
          </EditorialLink>
        </motion.div>
        <p className="home-image-note">Mariana Trench · 3,700 metres</p>
      </section>

      <section className="home-split-story section-blue">
        <motion.div {...fadeUp} className="home-split-image">
          <MarinePhoto
            src={PHOTOS.turtle}
            alt="Green sea turtle ascending through clear tropical water"
            attribution="Brocken Inaglory · CC BY-SA 3.0"
            attributionUrl="https://commons.wikimedia.org/wiki/File:Chelonia_mydas_is_going_for_the_air_edit.jpg"
            aspectClass="aspect-[5/4]"
          />
        </motion.div>
        <motion.div {...fadeUp} className="home-split-copy">
          <p className="home-section-kicker">03 · Notice what is there</p>
          <h2 className="editorial-heading">
            A closer look
            <br />
            changes everything.
          </h2>
          <p className="editorial-deck">
            Bring an underwater photograph. Compare the original with its
            detections, explore taxonomic confidence and preserve what the
            evidence actually shows.
          </p>
          <EditorialLink to="/photo-explorer">
            Open Photo Explorer
          </EditorialLink>
        </motion.div>
      </section>

      <section className="home-reef-story">
        <MarinePhoto
          src={PHOTOS.reef}
          alt="NOAA scientists surveying the living coral reef at Pagan Island"
          attribution="NOAA Fisheries / Damaris Torres-Pulliza · Public domain"
          attributionUrl="https://commons.wikimedia.org/wiki/File:NOAA_divers_coral_reef_Pagan_2022.png"
          aspectClass="absolute inset-0 h-full"
          className="absolute inset-0 h-full w-full"
        />
        <div className="home-reef-shade" aria-hidden="true" />
        <motion.div {...fadeUp} className="home-reef-copy">
          <p className="home-section-kicker">04 · From encounter to record</p>
          <h2 className="editorial-heading text-white">
            Every sighting
            <br />
            belongs somewhere.
          </h2>
          <p className="mt-5 max-w-xl text-base leading-relaxed text-white/85">
            Explore historical species records across the world’s oceans, then
            keep your own field notes in a naturalist’s journal.
          </p>
          <div className="mt-8 flex flex-wrap gap-6">
            <EditorialLink to="/atlas" light>
              <Globe2 className="h-4 w-4" aria-hidden="true" />
              Explore the Atlas
            </EditorialLink>
            <EditorialLink to="/encyclopedia" light>
              <BookOpen className="h-4 w-4" aria-hidden="true" />
              Browse the Encyclopedia
            </EditorialLink>
          </div>
        </motion.div>
      </section>

      <section className="home-journal-story">
        <div className="home-journal-copy">
          <motion.div {...fadeUp}>
            <p className="home-section-kicker">Keep a record of the encounter</p>
            <h2 className="editorial-heading">
              The field notes
              <br />
              <em>matter, too.</em>
            </h2>
            <p className="editorial-deck">
              Save discoveries, add depth and location when known, and return to
              the details long after the dive.
            </p>
            <EditorialLink to="/journal">
              <NotebookPen className="h-4 w-4" aria-hidden="true" />
              Open the Field Journal
            </EditorialLink>
          </motion.div>
        </div>
        <motion.div {...fadeUp} className="home-journal-card">
          <span className="journal-card-number">FIELD NOTE · 001</span>
          <h3 className="mt-5 font-serif text-3xl italic leading-tight text-[#23383A]">
            “The reef was awake with colour.”
          </h3>
          <div className="journal-card-rule" />
          <div className="flex items-center justify-between gap-4 text-xs text-[#5D6A5D]">
            <span>Depth, place, time &amp; observation</span>
            <NotebookPen className="h-5 w-5" aria-hidden="true" />
          </div>
        </motion.div>
      </section>

      <section className="home-closing">
        <p className="home-section-kicker">A local-first ocean expedition</p>
        <h2 className="font-serif text-4xl font-medium text-white sm:text-6xl">
          The next discovery
          <br />
          could be yours.
        </h2>
        <Link to="/photo-explorer" className="home-primary-link mt-8">
          <Film className="h-4 w-4" aria-hidden="true" />
          Start exploring
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
      </section>
    </div>
  );
}
