import {useEffect,useRef,useState} from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

export default function DestinationMap({place}) {
  const root = useRef(/** @type {HTMLDivElement|null} */ (null));
  const [tiles,setTiles]=useState('loading');
  useEffect(() => {
    const map = L.map(root.current,{scrollWheelZoom:false, tapHold:false}).setView(place.coords,12);
    const layer=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
      maxZoom:19,
    });
    let seenTile=false;
    const deadline=setTimeout(()=>{if(!seenTile)setTiles('error');},9000);
    layer.on('tileload',()=>{seenTile=true;setTiles('ready');});
    layer.on('load',()=>{if(!seenTile)setTiles('error');});
    layer.addTo(map);
    const marker = L.marker(place.coords, {title:`${place.city} city reference point`, alt:`${place.city} city reference point`,icon:L.divIcon({className:'leaflet-city-marker',html:'<span></span>',iconSize:[20,20],iconAnchor:[10,10]})}).addTo(map);
    marker.getElement()?.setAttribute('aria-label', `${place.city} city reference point`);
    const caption = document.createElement('span');
    caption.textContent = `${place.city}, ${place.country} (city reference point)`;
    marker.bindPopup(caption,{maxWidth:145,minWidth:120});
    return () => {clearTimeout(deadline);map.remove();};
  },[place]);
  return <><div ref={root} className="interactive-map" aria-label={`Interactive map of ${place.city}`} role="region" />{tiles==='error'&&<p role="status">Map tiles couldn’t load. Use the city map link below.</p>}</>;
}
