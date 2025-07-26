"""Module performing API calls to Semantic Scholar."""
# pylint: disable=locally-disabled, line-too-long
# OK Include DOI
# OK Publication data
# WIP Different query and merge result
# WIP No review papers
# WIP Restrict publisher
# WIP BatteryBERT
# OK Bulk Search

import time
import requests

def search(query, **kwargs):
    """Function to search for papers"""
    limit = kwargs.get('limit', None)
    fields = kwargs.get('fields', None)
    offset = kwargs.get('offset', None)
    publication_types = kwargs.get('publicationTypes', None)

    base_url = "https://api.semanticscholar.org/graph/v1/paper/search"

    q = "?query=" + query
    l = ""
    f = ""
    o = ""
    pt = ""

    if limit is not None:
        l = "&limit=" + str(limit)
    if fields is not (None or ""):
        f = "&fields=" + fields
    if offset is not None:
        o = "&offset=" + str(offset)
    if publication_types is not (None or ""):
        pt = "&publicationTypes=" + publication_types

    url = f"{base_url}{q}{o}{l}{f}{pt}"

    response = requests.get(url, timeout=1000)
    result = {}

    if response.status_code == 200:
        result = response.json()['data']
    elif response.status_code == 400:
        result = [response.json()]
    elif response.status_code == 429:
        time.sleep(2)
        return search(query, **kwargs)
    else:
        result = [response.status_code]
    return [result, url]

def search_bulk(query, **kwargs):
    """Function to search for papers using bulk search"""
    fields = kwargs.get('fields', None)
    publication_types = kwargs.get('publicationTypes', None)
    token = kwargs.get('token', None)
    year = kwargs.get('year', None)

    base_url = "https://api.semanticscholar.org/graph/v1/paper/search/bulk"

    q = "?query=" + query
    f = ""
    pt = ""
    t = ""
    y = ""

    if fields is not (None or ""):
        f = "&fields=" + fields
    if publication_types is not (None or ""):
        pt = "&publicationTypes=" + publication_types
    if token is not (None or ""):
        t = "&token=" + token
    if year is not (None or ""):
        y = "&year=" + year

    url = f"{base_url}{q}{f}{pt}{t}{y}"

    response = requests.get(url, timeout=1000)
    result = {}
    result_token = ""

    if response.status_code == 200:
        result = response.json()['data']
        result_token = response.json()['token']
    elif response.status_code == 400:
        result = [response.json()]
    elif response.status_code == 429:
        time.sleep(2)
        return search_bulk(query, **kwargs)
    else:
        result = [response.status_code]
    return [result, url, result_token]

def search_paper_details(DOI, **kwargs):
    """
    Function to search for papers using bulk search
    Example: search_paper_details("10.1021/acsami.1c01994", fields = "title,abstract,authors,year")
    """
    fields = kwargs.get('fields', None)
    # publication_types = kwargs.get('publicationTypes', None)
    # token = kwargs.get('token', None)
    # year = kwargs.get('year', None)

    base_url = "https://api.semanticscholar.org/graph/v1/paper"

    d = "/DOI:" + DOI
    # f = ""
    # pt = ""
    # t = ""
    # y = ""

    if fields is not (None or ""):
        f = "?fields=" + fields
    # if publication_types is not (None or ""):
    #     pt = "&publicationTypes=" + publication_types
    # if token is not (None or ""):
    #     t = "&token=" + token
    # if year is not (None or ""):
    #     y = "&year=" + year

    url = f"{base_url}{d}{f}"

    response = requests.get(url, timeout=1000)
    result = {}
    result_token = ""

    if response.status_code == 200:
        result = response.json()
    elif response.status_code == 400:
        result = [response.json()]
    elif response.status_code == 429:
        time.sleep(2)
        return search_bulk(DOI, **kwargs)
    else:
        result = [response.status_code]
    return [result, url, result_token]

def search_bulk(DOI, publication_types=None, subscription=None, fields=None):
    """
    Make a search query to the Semantic Scholar API
    Args:
        DOI (str or list): DOI of the paper to search for, or list of DOIs
        publication_types (str): filter by publication types (comma-separated)
        subscription (str): filter by subscription types (comma-separated)
        fields (str): fields to return (comma-separated)
    Returns:
        list: search results
    """
    base_url = "https://api.semanticscholar.org/graph/v1/paper/"
    if isinstance(DOI, list):
        ids = ",".join(["DOI:" + paper_doi for paper_doi in DOI])
        url = base_url + "batch"
    else:
        ids = "DOI:" + DOI
        url = base_url + DOI

    params = {}
    if fields is not None:
        params["fields"] = fields
    
    # Fix the problematic concatenation by ensuring publication_types is a string
    if publication_types is not None:
        params["publicationTypes"] = publication_types
    
    # Do the same safety check for subscription parameter
    if subscription is not None:
        params["subscription"] = subscription

    headers = {"Accept": "application/json"}

    if isinstance(DOI, list):
        response = requests.post(url, params=params, json={"ids": ids.split(",")})
    else:
        response = requests.get(url, headers=headers, params=params)

    if response.status_code == 200:
        results = response.json()
        return results if isinstance(DOI, list) else [results]
    else:
        return [[response.status_code, response.text]]