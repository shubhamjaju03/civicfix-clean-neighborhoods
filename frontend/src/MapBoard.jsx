import React from 'react'
import {MapContainer,Marker,Popup,TileLayer} from 'react-leaflet'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import {validGPS} from './scenario.mjs'
import {directions} from './data'

export default function MapBoard({items,link}){
  const geo=items.filter(validGPS)
  if(!geo.length)return <p>No coordinates available for these reports.</p>
  const points=geo.map(x=>[x.latitude,x.longitude])
  return <div className="map"><MapContainer key={geo.map(i=>i.id).join()} bounds={points} boundsOptions={{padding:[40,40],maxZoom:16}}>
    <TileLayer url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'/>
    {geo.map((issue,index)=><Marker key={issue.id} title={issue.title} position={points[index]} icon={L.divIcon({className:'pin '+issue.status.split(' ')[0], iconSize:[32,32],html:String(Number(issue.priority))})}>
      <Popup><strong>{issue.title}</strong><p>{issue.location}</p><a {...link('/issues/'+issue.id)}>View report</a> · <a href={directions(issue)} target="_blank" rel="noreferrer">Navigate</a></Popup>
    </Marker>)}
  </MapContainer><small>Markers show priority scores. Map tiles require a connection.</small></div>
}
