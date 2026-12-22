import React from "react";
import MarinePhoto from "./MarinePhoto";

export default function EditorialMasthead({
  eyebrow,
  title,
  description,
  image,
  alt,
  attribution,
  attributionUrl,
}) {
  return (
    <header className="editorial-masthead">
      <MarinePhoto
        src={image}
        alt={alt}
        attribution={attribution}
        attributionUrl={attributionUrl}
        aspectClass="absolute inset-0 h-full"
        className="absolute inset-0 h-full w-full"
      />
      <div className="editorial-masthead-shade" aria-hidden="true" />
      <div className="editorial-masthead-content">
        <p className="home-section-kicker">{eyebrow}</p>
        <h1 className="editorial-heading text-white">{title}</h1>
        <p className="editorial-masthead-deck">{description}</p>
      </div>
    </header>
  );
}
