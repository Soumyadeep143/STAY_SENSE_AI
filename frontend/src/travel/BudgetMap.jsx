import {useEffect,useRef,useState} from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

const COLORS={area:'#19443a',attraction:'#a8562a'};
const LABELS={area:'Area',attraction:'Attraction'};

/**
 * The trip map. Real coordinates only, OpenStreetMap tiles with their
 * attribution, a filter per category that actually has a pin, and a plain
 * message when tiles fail to load.
 */
export default function BudgetMap({mapData}) {
  const root=useRef(/** @type {HTMLDivElement|null} */ (null));
  const layerRef=useRef(/** @type {any[]} */ ([]));
  const [tiles,setTiles]=useState('loading');
  const [map,setMap]=useState(/** @type {any} */ (null));
  const [kinds,setKinds]=useState(/** @type {string[]} */ (mapData.categories));

  useEffect(()=>{
    const instance=L.map(root.current,{scrollWheelZoom:false,tapHold:false});
    const tilesLayer=L.tileLayer(mapData.tile_url,{
      attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
      maxZoom:19,
    });
    let seenTile=false;
    const deadline=setTimeout(()=>{if(!seenTile)setTiles('error');},9000);
    tilesLayer.on('tileload',()=>{seenTile=true;setTiles('ready');});
    tilesLayer.on('load',()=>{if(!seenTile)setTiles('error');});
    tilesLayer.addTo(instance);
    setMap(instance);
    return ()=>{clearTimeout(deadline);instance.remove();};
  },[mapData]);

  useEffect(()=>{
    if(!map)return;
    layerRef.current.forEach(layer=>layer.remove());
    layerRef.current=[];
    const visible=mapData.stops.filter(stop=>kinds.includes(stop.kind));
    visible.forEach(stop=>{
      const marker=L.circleMarker([stop.lat,stop.lon],{radius:9,color:'#fffefa',weight:2,fillColor:COLORS[stop.kind]||'#19443a',fillOpacity:1});
      const body=document.createElement('span');
      body.textContent=`${stop.label} · ${LABELS[stop.kind]||stop.kind}`;
      marker.bindPopup(body,{maxWidth:200});
      marker.bindTooltip(stop.label,{direction:'top'});
      marker.addTo(map);
      layerRef.current.push(marker);
    });
    if(visible.length)map.fitBounds(visible.map(stop=>[stop.lat,stop.lon]),{padding:[34,34],maxZoom:12});
    else if(mapData.center)map.setView([mapData.center.lat,mapData.center.lon],11);
  },[map,kinds,mapData]);

  const toggle=kind=>setKinds(current=>current.includes(kind)?current.filter(item=>item!==kind):[...current,kind]);
  const counts=mapData.categories.map(kind=>({kind,count:mapData.stops.filter(stop=>stop.kind===kind).length}));

  return <div className="map-block">
    <div className="map-filters" role="group" aria-label="Map categories">
      {counts.map(({kind,count})=><label key={kind} className="map-filter">
        <input type="checkbox" checked={kinds.includes(kind)} onChange={()=>toggle(kind)}/>
        <span>{LABELS[kind]||kind} ({count})</span>
      </label>)}
    </div>
    <div ref={root} className="interactive-map budget-map" role="region" aria-label={`Map of ${mapData.stops.length} located stops`}/>
    {tiles==='error'&&<p className="help-copy" role="status">Map tiles did not load. The coordinates below still apply; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> holds the same data.</p>}
    <ul className="map-stops">{mapData.stops.map(stop=><li key={stop.id}>
      <span className="map-dot" data-kind={stop.kind} aria-hidden="true"/>{stop.label}
      <a href={`https://www.openstreetmap.org/?mlat=${stop.lat}&mlon=${stop.lon}#map=13/${stop.lat}/${stop.lon}`} target="_blank" rel="noreferrer">view<span className="sr-only"> (opens in a new tab)</span></a>
      <span className="cost-basis">{stop.lat}, {stop.lon} · {stop.source.publisher} {stop.source.id}</span>
    </li>)}</ul>
    {mapData.unavailable_categories.map(item=><p key={item.kind} className="help-copy">{item.reason}</p>)}
  </div>;
}
