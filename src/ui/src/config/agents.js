export const AGENTS = [
  {
    id: 'milton',
    name: 'Milton',
    subtitle: 'Extract sheet & page info from a PNG blueprint',
    endpoint: '/page_info',
    uploadField: 'image',
    accent: '#73B1F4',
  },
  {
    id: 'surveyor',
    name: 'Surveyor',
    subtitle: 'Extract the project title from a PNG blueprint',
    endpoint: '/project_title',
    uploadField: 'image',
    accent: '#A93CEC',
  },
  {
    id: 'labrador',
    name: 'Labrador',
    subtitle: 'Extract project team & contacts from a PNG blueprint',
    endpoint: '/project_team',
    uploadField: 'image',
    accent: '#4CC2AD',
  },
  {
    id: 'notary',
    name: 'Notary',
    subtitle: 'Verify team credentials & seals from a PNG blueprint',
    endpoint: '/notary_team_details',
    uploadField: 'image',
    accent: '#384A8E',
  },
];
