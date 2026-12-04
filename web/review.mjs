// Interpret only visible field paths. Private setting values never enter these prompts.
const prompts = new Map(Object.entries({
  ports:['Published port','Check the host address, host port and container port. Test the route your clients or reverse proxy actually use.'],
  expose:['Internal port','Check which other services connect to this container port.'],
  volumes:['Storage mount','Check the source, destination and write mode. A different source can make existing data appear missing. Verify the backup and mount before allowing writes.'],
  image:['Container image','Check the tag or digest and release notes. Confirm compatibility with existing data and keep a rollback plan.'],
  build:['Build settings','Check the build context, Dockerfile and arguments used to produce the image.'],
  environment:['Environment setting','Check how the application reads this setting. A missing variable, an inherited value and an empty string can behave differently.'],
  env_file:['Environment file','Review the referenced file separately. Its contents are outside this comparison.'],
  read_only:['Root filesystem','Check whether the process needs writable paths for logs, caches or temporary files. Review its mounts separately.'],
  restart:['Restart policy','Check what should happen after a crash or a host restart.'],
  healthcheck:['Health check','Verify the command, timing and dependencies that wait for this service to become healthy.'],
  depends_on:['Startup dependency','Check which services must start first and whether they need to be ready before this one starts.'],
  networks:['Network membership','Check that callers still share a network and can resolve the intended service name.'],
  network_mode:['Network mode','Review connectivity and port publishing under the selected network mode.'],
  command:['Startup command','Check the arguments passed to the image and whether the process should exit or keep running.'],
  entrypoint:['Entrypoint','Check which process will start and whether initialization still runs.'],
  user:['Process user','Check permissions on mounted files and directories.'],
  privileged:['Container privileges','Confirm which host permissions this workload needs.'],
  secrets:['Secret reference','Check the referenced source and which services can read it. Keep sensitive values out of shared reports.'],
  labels:['Service label','Check tools that read these labels, such as routing or monitoring integrations.']
}));

export function review(change) {
  const parts=change.path.split('/').slice(1).map(s=>s.replaceAll('~1','/').replaceAll('~0','~'));
  if(parts[0]!=='services') return {title:'Project setting · '+parts[0],check:'Review the services that use this shared definition and any external files it references.'};
  const [,service,field,...rest]=parts;
  if(!field) return change.kind==='removed'
    ? {title:service+' disappears from the file',check:'Check callers, dependencies and persistent data. A running container may remain until you explicitly remove it.'}
    : {title:service+' joins the project',check:'Review its image, storage, ports and startup requirements. Check whether another service must connect to it.'};
  const [label,check]=prompts.get(field) || [field.replaceAll('_',' '),'Check this setting against the service requirements and the resolved Compose configuration.'];
  const item=rest.length ? ' · '+rest.map((v,i)=>i===0 && ['ports','volumes','expose'].includes(field) && /^\d+$/.test(v)?'entry '+(Number(v)+1):v).join(' / ') : '';
  return {title:service+' · '+label+item,check};
}
