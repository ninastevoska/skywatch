# SkyWatch – Functional Specification

## 1. Project Overview

SkyWatch is a web application designed to help users discover astronomical events and plan their observations. It integrates astronomical, meteorological, geographical and tourism data from multiple external sources to provide a unified and personalized user experience.

The main objective is to help users determine what to observe, when and where to observe it, and how to prepare for the observation.

The application builds upon the components developed throughout the course, reusing and adapting their functionality where appropriate.

## 2. Core Functional Requirements

The following functionalities define the scope of the first complete version of SkyWatch. They represent the mandatory requirements of the final project.

### 2.1. Astronomical Events

Users can discover astronomical events and access relevant information about them.

- Browse astronomical events through a list and calendar view.
- Search and filter events by type and date.
- View detailed information about selected events.
- Explore events globally or based on a selected geographical location.
- Save interesting events and initiate observation planning.

### 2.2. Observation Planner

Users can plan astronomical observations by combining astronomical and meteorological information.

- Select an astronomical event and an observation location.
- Check astronomical visibility and available weather forecasts.
- Evaluate weather conditions and identify suitable observation periods.
- Compare observation conditions across different locations.
- Obtain AI-generated recommendations for equipment and observation planning.
- Create and save a personalized observation plan.

### 2.3. Location Explorer

Users can discover potential observation locations and plan their journeys.

- Select a starting location, transportation mode and travel constraints.
- Discover reachable areas and candidate observation locations.
- Explore, filter and compare locations using an interactive map.
- Calculate routes, travel distances and estimated travel times.
- Access tourism statistics for selected destinations within Slovenia.
- Obtain AI-assisted location recommendations based on available geographical data.
- Save selected locations or use them in an observation plan.

### 2.4. Astronomy News

Users can stay informed about astronomical developments and upcoming phenomena.

- Browse automatically collected astronomical news from NASA.
- Search, filter and sort published articles.
- View article summaries, publication dates, images and original sources.
- Access original articles and save interesting news.

### 2.5. My SkyWatch

Users can manage their personal information, preferences and observation activities.

- Register, sign in and manage their user profile.
- Configure basic observation and travel preferences.
- Manage saved astronomical events, locations and news.
- Create, view, edit and delete observation plans.
- Mark observations as planned, completed or cancelled.
- Export and import observation data using XML and JSON.
- Add astronomical events and planned observations to Google Calendar with reminders.

## 3. Additional Functional Requirements

The following functionalities extend the core application and may be implemented after the first complete version is operational, depending on the available development time.

- An extended observation journal containing personal notes and actual observation conditions.
- Historical tracking of changes in weather forecasts and observation conditions.
- Light pollution data integration for more accurate location recommendations.
- Automatic association of astronomical news with relevant astronomical events.
- Advanced personalization based on user preferences and observation history.
- Extended Google Calendar synchronization.
- Automatic reassessment of saved observation plans as new weather forecasts become available.

## 4. General Application Requirements

SkyWatch must function as a coherent and interactive web application rather than a collection of independent components.

The application must integrate data from at least four external sources, incorporate the required integration technologies covered during the course, and ensure data freshness through periodic updates or on-demand retrieval.

Persistent application and user data must be stored in a database. Existing components should be reused wherever appropriate, while allowing architectural and implementation changes that improve the consistency, maintainability and usability of the final application.

Development should prioritize the completion of core functionalities before introducing additional features.