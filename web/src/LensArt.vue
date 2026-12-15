<template>
  <svg class="lens-art" viewBox="0 0 320 240" aria-hidden="true">
    <defs>
      <linearGradient id="paper" x2=".7" y2="1">
        <stop stop-color="#fff"/><stop offset="1" stop-color="#c7d5ff"/>
      </linearGradient>
      <linearGradient id="glass" x2=".8" y2="1">
        <stop stop-color="#95f2ff"/><stop offset="1" stop-color="#5472f7"/>
      </linearGradient>
      <clipPath id="scope"><circle cx="194" cy="132" r="39"/></clipPath>
    </defs>
    <g class="orbits" fill="none" stroke="#e0edff" stroke-opacity=".32">
      <ellipse cx="160" cy="120" rx="156" ry="65" transform="rotate(-25 160 120)"/>
      <circle cx="160" cy="120" r="110" stroke-dasharray="2 6"/>
      <circle cx="160" cy="120" r="95"/>
      <circle cx="292" cy="48" r="4" fill="#94ebff"/>
      <circle cx="50" cy="204" r="3" fill="white"/>
    </g>
    <g class="papers">
      <rect x="84" y="49" width="130" height="154" rx="12" fill="#93afff" transform="rotate(-14 149 126)"/>
      <g transform="rotate(9 160 110)">
        <rect x="95" y="34" width="132" height="160" rx="11" fill="url(#paper)"/>
        <path d="M110 54h52m-52 10h87" stroke="#445fd1" stroke-width="5" stroke-linecap="round"/>
        <rect x="109" y="77" width="47" height="40" rx="5" fill="#93b8ff"/>
        <path d="M110 112l15-17 9 9 8-6 14 14Z" fill="#566deb"/>
        <circle cx="143" cy="87" r="5" fill="#f9feff"/>
        <path d="M166 80h45m-45 11h39m-39 11h44m-44 11h26m-82 15h97m-97 11h85m-85 11h94m-94 11h101m-101 11h64" stroke="#9daee4" stroke-width="4" stroke-linecap="round"/>
      </g>
    </g>
    <g class="lens">
      <path d="M224 163l40 40" stroke="#354799" stroke-width="19" stroke-linecap="round"/>
      <path d="M228 165l37 37" stroke="#aac8ff" stroke-width="13" stroke-linecap="round"/>
      <circle cx="194" cy="132" r="46" fill="url(#glass)" stroke="#fff" stroke-width="7"/>
      <g clip-path="url(#scope)">
        <path d="M153 146l21-17 17 8 19-26 26 10" fill="none" stroke="white" stroke-width="5" stroke-linejoin="round"/>
        <circle cx="210" cy="111" r="6" fill="#e7fffe"/>
        <path d="M163 155l43-64" stroke="white" stroke-width="19" opacity=".18"/>
      </g>
    </g>
    <path fill="#c1f9ff" d="M61 43l4 12 12 4-12 4-4 12-4-12-12-4 12-4zm207 38 3 8 8 3-8 3-3 8-3-8-8-3 8-3z"/>
  </svg>
</template>
