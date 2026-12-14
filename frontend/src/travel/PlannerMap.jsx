import {useEffect,useRef,useState} from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

export default function PlannerMap({city,stay,stops}) {
  const root = useRef(/** @type {HTMLDivElement|null} */ (null));
  const [tiles,setTiles]=useState('loading');
  const signature=[stay.id,...stops.map(place=>place.id)].join(',');
  useEffect(() => {
    const points=[stay,...stops];
    const map = L.map(root.current,{scrollWheelZoom:false, tapHold:false}).setView(city.center,12);
    const layer=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
      maxZoom:19,
    });
    let seenTile=false;
    const deadline=setTimeout(()=>{if(!seenTile)setTiles('error');},9000);
    layer.on('tileload',()=>{seenTile=true;setTiles('ready');});
    layer.on('load',()=>{if(!seenTile)setTiles('error');});
    layer.addTo(map);
    for(const place of points){
      const isStay=place.id===stay.id;
      const marker=L.circleMarker(place.coords,{radius:isStay?9:6,weight:2,color:isStay?'#1b543b':'#3b5b7a',fillColor:isStay?'#1b543b':'#3b5b7a',fillOpacity:.85}).addTo(map);
      const caption=document.createElement('span');
      caption.textContent=isStay?`Lodging reference: ${place.name}`:place.name;
      marker.bindPopup(caption,{maxWidth:180,minWidth:120});
      marker.getElement()?.setAttribute('aria-label',caption.textContent);
    }
    if(points.length>1)map.fitBounds(L.latLngBounds(points.map(place=>place.coords)).pad(.18),{maxZoom:14});
    return () => {clearTimeout(deadline);map.remove();};
  },[signature]);
  return <><div ref={root} className="interactive-map planner-map" role="region" aria-label={`Map of the lodging reference and itinerary stops in ${city.name}`} />{tiles==='error'&&<p role="status">Map tiles couldn’t load. Each stop above still lists its own location link.</p>}</>;
}
